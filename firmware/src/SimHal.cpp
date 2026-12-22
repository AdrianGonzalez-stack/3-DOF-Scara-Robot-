#include "SimHal.h"

#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <sstream>

namespace fs = std::filesystem;

bool MemParamStore::load(void* data, size_t size) {
  if (!has_ && !file_.empty()) {
    std::ifstream f(file_, std::ios::binary);
    if (f) {
      std::ostringstream ss;
      ss << f.rdbuf();
      blob_ = ss.str();
      has_ = true;
    }
  }
  if (!has_ || blob_.size() != size) return false;
  std::memcpy(data, blob_.data(), size);
  return true;
}

bool MemParamStore::save(const void* data, size_t size) {
  blob_.assign(static_cast<const char*>(data), size);
  has_ = true;
  if (!file_.empty()) {
    std::ofstream f(file_, std::ios::binary | std::ios::trunc);
    if (!f) return false;
    f.write(blob_.data(), static_cast<std::streamsize>(blob_.size()));
  }
  return true;
}

bool MemParamStore::erase() {
  blob_.clear();
  has_ = false;
  if (!file_.empty()) {
    std::error_code ec;
    fs::remove(file_, ec);
  }
  return true;
}

// ---------------------------------------------------------------------------
bool MemFs::begin() {
  if (dir_.empty()) return true;
  std::error_code ec;
  if (!fs::exists(dir_, ec)) return true;
  for (const auto& e : fs::recursive_directory_iterator(dir_, ec)) {
    if (!e.is_regular_file()) continue;
    std::string rel = "/" + fs::relative(e.path(), dir_).generic_string();
    std::ifstream f(e.path(), std::ios::binary);
    std::ostringstream ss;
    ss << f.rdbuf();
    files_[rel] = ss.str();
  }
  return true;
}

bool MemFs::readFile(const char* path, char* buf, size_t cap, size_t* len) {
  auto it = files_.find(path);
  if (it == files_.end() || it->second.size() + 1 > cap) return false;
  std::memcpy(buf, it->second.data(), it->second.size());
  buf[it->second.size()] = '\0';
  if (len) *len = it->second.size();
  return true;
}

bool MemFs::writeFile(const char* path, const char* data, size_t len) {
  files_[path] = std::string(data, len);
  if (!dir_.empty()) {
    const fs::path p = fs::path(dir_) / std::string(path).substr(1);
    std::error_code ec;
    fs::create_directories(p.parent_path(), ec);
    std::ofstream f(p, std::ios::binary | std::ios::trunc);
    if (!f) return false;
    f.write(data, static_cast<std::streamsize>(len));
  }
  return true;
}

bool MemFs::remove(const char* path) {
  const bool had = files_.erase(path) > 0;
  if (had && !dir_.empty()) {
    std::error_code ec;
    fs::remove(fs::path(dir_) / std::string(path).substr(1), ec);
  }
  return had;
}

bool MemFs::exists(const char* path) { return files_.count(path) > 0; }

int MemFs::list(const char* dir, void (*fn)(const char*, size_t, void*), void* ctx) {
  std::string prefix = std::string(dir);
  if (prefix.empty() || prefix.back() != '/') prefix += '/';
  int n = 0;
  for (const auto& kv : files_) {
    if (kv.first.rfind(prefix, 0) == 0 && kv.first.find('/', prefix.size()) == std::string::npos) {
      fn(kv.first.c_str() + prefix.size(), kv.second.size(), ctx);
      ++n;
    }
  }
  return n;
}
