// Simulador SIL del robot (entorno sim_native): el MISMO firmware (Robot, Axis, Shell...)
// compilado para el PC, con la planta física simulada y un servidor TCP que habla el mismo
// protocolo que el puerto serie. robotctl, la GUI y los scripts se conectan con
// socket://127.0.0.1:7777 sin cambios.
//
// Uso:  program.exe [--port 7777] [--realtime] [--plant plant.ini] [--data carpeta]
//                   [--params fichero.bin] [--allow-no-home] [--trace traza.csv] [--seed N]
// Clientes: el 1º hace de canal "usb", el 2º de "bt" y el 3º de "tcp" (para probar el árbitro).
// Las cabeceras del firmware van antes que las del sistema: windows.h define macros
// genéricas (ERROR, min, max...) que chocarían con los enums del control.
#include "SimWorld.h"

#include <cerrno>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <string>
#include <thread>
#include <vector>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOGDI
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <winsock2.h>
#include <ws2tcpip.h>
using sock_t = SOCKET;
#define CLOSESOCK closesocket
#define SOCK_INVALID INVALID_SOCKET
#else
#include <arpa/inet.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <unistd.h>
using sock_t = int;
#define CLOSESOCK close
#define SOCK_INVALID (-1)
#endif

namespace {

void setNonBlocking(sock_t s) {
#ifdef _WIN32
  u_long one = 1;
  ioctlsocket(s, FIONBIO, &one);
#else
  fcntl(s, F_SETFL, fcntl(s, F_GETFL, 0) | O_NONBLOCK);
#endif
  int one2 = 1;
  setsockopt(s, IPPROTO_TCP, TCP_NODELAY, reinterpret_cast<const char*>(&one2), sizeof(one2));
}

class SocketTransport : public hal::ITransport {
 public:
  SocketTransport(sock_t s, const char* name) : s_(s), name_(name) {}
  int available() override { return static_cast<int>(rx_.size() - pos_); }
  int read() override {
    if (pos_ >= rx_.size()) return -1;
    const int c = static_cast<unsigned char>(rx_[pos_++]);
    if (pos_ == rx_.size()) { rx_.clear(); pos_ = 0; }
    return c;
  }
  void write(const char* d, size_t n) override {
    if (!open_) return;
    size_t sent = 0;
    int spins = 0;
    while (sent < n && spins < 2000) {
      const int w = send(s_, d + sent, static_cast<int>(n - sent), 0);
      if (w > 0) { sent += static_cast<size_t>(w); continue; }
      ++spins;
      std::this_thread::sleep_for(std::chrono::microseconds(200));
    }
  }
  bool connected() override { return open_; }
  const char* name() const override { return name_; }
  // Lee del socket al búfer; false si el cliente se ha ido
  bool pump() {
    char buf[1024];
    for (;;) {
      const int r = recv(s_, buf, sizeof(buf), 0);
      if (r > 0) { rx_.append(buf, static_cast<size_t>(r)); continue; }
      if (r == 0) { open_ = false; return false; }
#ifdef _WIN32
      if (WSAGetLastError() == WSAEWOULDBLOCK) return true;
#else
      if (errno == EAGAIN || errno == EWOULDBLOCK) return true;
#endif
      open_ = false;
      return false;
    }
  }
  sock_t sock() const { return s_; }

 private:
  sock_t s_;
  const char* name_;
  std::string rx_;
  size_t pos_ = 0;
  bool open_ = true;
};

struct Client {
  std::unique_ptr<SocketTransport> t;
  std::unique_ptr<Shell> sh;
  uint8_t ch;
};

void usage() {
  std::printf("sim_native [--port 7777] [--realtime] [--plant f.ini] [--data dir] [--params f.bin]\n"
              "           [--allow-no-home] [--trace f.csv] [--seed N] [--max-seconds S]\n");
}

}  // namespace

int main(int argc, char** argv) {
  int port = 7777;
  bool realtime = false;
  const char* plantFile = nullptr;
  const char* dataDir = nullptr;
  const char* paramFile = nullptr;
  const char* traceFile = nullptr;
  bool allowNoHome = false;
  double maxSeconds = 0;
  PlantParams pp;
  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    auto next = [&]() -> const char* { return i + 1 < argc ? argv[++i] : ""; };
    if (a == "--port") port = std::atoi(next());
    else if (a == "--realtime") realtime = true;
    else if (a == "--plant") plantFile = next();
    else if (a == "--data") dataDir = next();
    else if (a == "--params") paramFile = next();
    else if (a == "--trace") traceFile = next();
    else if (a == "--allow-no-home") allowNoHome = true;
    else if (a == "--seed") pp.seed = static_cast<uint32_t>(std::atoi(next()));
    else if (a == "--max-seconds") maxSeconds = std::atof(next());
    else { usage(); return 2; }
  }
  if (plantFile) {
    char err[128] = "";
    if (!loadPlantIni(plantFile, pp, err, sizeof(err))) {
      std::fprintf(stderr, "plant: %s\n", err);
      return 2;
    }
    if (err[0]) std::fprintf(stderr, "plant: aviso %s\n", err);
  }

#ifdef _WIN32
  WSADATA wsa;
  WSAStartup(MAKEWORD(2, 2), &wsa);
#endif
  sock_t ls = socket(AF_INET, SOCK_STREAM, 0);
  int yes = 1;
  setsockopt(ls, SOL_SOCKET, SO_REUSEADDR, reinterpret_cast<const char*>(&yes), sizeof(yes));
  sockaddr_in addr{};
  addr.sin_family = AF_INET;
  addr.sin_port = htons(static_cast<uint16_t>(port));
  addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  if (bind(ls, reinterpret_cast<sockaddr*>(&addr), sizeof(addr)) != 0 || listen(ls, 4) != 0) {
    std::fprintf(stderr, "no se puede abrir el puerto %d\n", port);
    return 1;
  }
  setNonBlocking(ls);

  SimWorld world(pp, dataDir, paramFile);
  world.begin();
  world.robot().setAllowNoHome(allowNoHome);
  FILE* trace = traceFile ? std::fopen(traceFile, "w") : nullptr;
  if (trace) std::fprintf(trace, "t_ms,q1,q2,q3,i1,i2,i3,duty1,duty2,duty3,grip_deg,state\n");

  std::printf("SIM listo en socket://127.0.0.1:%d (%s)\n", port, realtime ? "tiempo real" : "rápido");
  std::fflush(stdout);

  std::vector<Client> clients;
  const uint8_t channelOrder[] = {CH_USB, CH_BT, CH_TCP};
  const char* channelNames[] = {"usb", "bt", "tcp"};
  auto wall0 = std::chrono::steady_clock::now();
  const uint64_t sim0 = world.clock().nowUs();
  uint32_t traceDiv = 0;

  for (;;) {
    // Nuevas conexiones
    sockaddr_in ca{};
#ifdef _WIN32
    int cl = sizeof(ca);
#else
    socklen_t cl = sizeof(ca);
#endif
    sock_t cs = accept(ls, reinterpret_cast<sockaddr*>(&ca), &cl);
    if (cs != SOCK_INVALID) {
      setNonBlocking(cs);
      uint8_t ch = CH_NONE;
      const char* nm = "tcp";
      for (int k = 0; k < 3 && ch == CH_NONE; ++k) {
        bool used = false;
        for (auto& c : clients) used = used || c.ch == channelOrder[k];
        if (!used) { ch = channelOrder[k]; nm = channelNames[k]; }
      }
      if (ch == CH_NONE) {
        CLOSESOCK(cs);
      } else {
        Client c;
        c.t.reset(new SocketTransport(cs, nm));
        c.sh.reset(new Shell(world.robot(), c.t.get(), ch));
        c.ch = ch;
        char hello[160];
        const int n = std::snprintf(hello, sizeof(hello), "# Robot SCARA R-P-R fw %s (sim) canal=%s\n# Ejes DESHABILITADOS. 'help' para ver los comandos.\n",
                                    FW_VERSION, nm);
        c.t->write(hello, static_cast<size_t>(n));
        clients.push_back(std::move(c));
      }
    }
    // Entrada y consolas
    for (auto& c : clients) {
      c.t->pump();
      c.sh->poll();
    }
    // Clientes desconectados
    for (size_t k = 0; k < clients.size();) {
      if (!clients[k].t->connected()) {
        world.robot().channelLost(clients[k].ch);
        CLOSESOCK(clients[k].t->sock());
        clients.erase(clients.begin() + static_cast<long>(k));
      } else {
        ++k;
      }
    }
    // Avance del tiempo simulado
    const auto wallNow = std::chrono::steady_clock::now();
    const uint64_t wallUs = static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::microseconds>(wallNow - wall0).count());
    const uint64_t simElapsed = world.clock().nowUs() - sim0;
    Robot& r = world.robot();
    const bool active = r.busy() || r.runner().running() || r.gripper().busy(world.clock().millis());
    bool stepped = false;
    if (realtime || !active) {
      // Al ritmo del reloj de pared (también en reposo en modo rápido)
      if (simElapsed + 5000 <= wallUs) { world.step(); stepped = true; }
      if (!realtime && simElapsed > wallUs) wall0 -= std::chrono::microseconds(simElapsed - wallUs);
    } else {
      for (int k = 0; k < 20; ++k) world.step();  // 100 ms simulados por vuelta
      stepped = true;
    }
    if (stepped && trace && ++traceDiv >= 2) {
      traceDiv = 0;
      const SimPlant& pl = world.plant();
      std::fprintf(trace, "%lu,%.4f,%.4f,%.4f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.1f,%s\n",
                   static_cast<unsigned long>(world.clock().millis()), pl.state(0).qLoad, pl.state(1).qLoad,
                   pl.state(2).qLoad, pl.state(0).i, pl.state(1).i, pl.state(2).i,
                   static_cast<double>(r.axis(0).duty()), static_cast<double>(r.axis(1).duty()),
                   static_cast<double>(r.axis(2).duty()), pl.gripperAngle(), robotStateName(r.state()));
    }
    // Eventos -> todos los clientes
    const std::string ev = world.drainEvents();
    if (!ev.empty()) {
      for (auto& c : clients) c.t->write(ev.data(), ev.size());
    }
    if (world.sys().restartRequested) {
      world.sys().restartRequested = false;
      for (auto& c : clients) c.t->write("# reinicio (simulado)\n", 22);
    }
    if (maxSeconds > 0 && static_cast<double>(world.clock().nowUs() - sim0) * 1e-6 > maxSeconds) break;
    if (!stepped) std::this_thread::sleep_for(std::chrono::microseconds(500));
  }
  if (trace) std::fclose(trace);
  for (auto& c : clients) CLOSESOCK(c.t->sock());
  CLOSESOCK(ls);
#ifdef _WIN32
  WSACleanup();
#endif
  return 0;
}
