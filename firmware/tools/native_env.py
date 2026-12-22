# Script previo de PlatformIO para los entornos de PC (native, sim_native).
# - En Windows enlaza Winsock (ws2_32) para el servidor TCP del simulador y genera un
#   ejecutable estático (no depende de las DLL de MinGW).
# - Si gcc no está en el PATH, prueba la instalación de WinLibs hecha con winget.
import glob
import os
import sys

Import("env")  # noqa: F821  (lo inyecta PlatformIO)

if sys.platform.startswith("win"):
    if not any(os.path.exists(os.path.join(p, "gcc.exe")) for p in os.environ.get("PATH", "").split(os.pathsep)):
        cands = glob.glob(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Packages",
                                       "BrechtSanders.WinLibs*", "mingw64", "bin"))
        if cands:
            env.PrependENVPath("PATH", cands[0])  # noqa: F821
    env.Append(LIBS=["ws2_32"])  # noqa: F821
    env.Append(LINKFLAGS=["-static"])  # noqa: F821
