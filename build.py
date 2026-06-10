"""
build.py  —  compile moto_physics.c into a Python extension on Windows
Run once from VS Code terminal:  python build.py
"""
import sys
import os
import sysconfig
import subprocess

def main():
    inc     = sysconfig.get_path("include")
    ext     = sysconfig.get_config_var("EXT_SUFFIX")   # .cp314-win_amd64.pyd etc
    lib_dir = os.path.join(sys.prefix, "libs")          # where python314.lib lives
    pyver   = f"python{sys.version_info.major}{sys.version_info.minor}"  # e.g. python314

    src = "moto_physics.c"
    out = f"moto_physics{ext}"

    if not os.path.exists(src):
        print(f"ERROR: {src} not found in current directory.")
        print(f"Current dir: {os.getcwd()}")
        sys.exit(1)

    print(f"Include : {inc}")
    print(f"Lib dir : {lib_dir}")
    print(f"Pylib   : {pyver}")
    print(f"Output  : {out}")
    print()

    # MSVC
    cmd_msvc = [
        "cl", "/LD", "/O2", "/nologo",
        src,
        f"/I{inc}",
        "/link",
        f"/LIBPATH:{lib_dir}",
        f"/OUT:{out}",
    ]

    # GCC (MinGW / winlibs)
    # Must explicitly pass -lpython314 and -L libs folder.
    # Without this MinGW can't resolve __imp_Py_BuildValue etc.
    cmd_gcc = [
        "gcc", "-O2", "-shared",
        f"-I{inc}",
        src,
        "-o", out,
        f"-L{lib_dir}",
        f"-l{pyver}",
        "-lm",
    ]

    def try_build(cmd, name):
        print(f"Trying {name}...")
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0 and os.path.exists(out):
                print(f"SUCCESS with {name}!")
                print(f"Built: {out}")
                return True
            else:
                print(f"{name} failed:")
                if result.stdout: print(result.stdout[-800:])
                if result.stderr: print(result.stderr[-800:])
                return False
        except FileNotFoundError:
            print(f"{name} not found on PATH.")
            return False

    if try_build(cmd_msvc, "MSVC (cl.exe)"):
        for f in ["moto_physics.obj", "moto_physics.exp", "moto_physics.lib"]:
            if os.path.exists(f):
                os.remove(f)
        print("\nDone!  Run:  python moto_sim_v5.py")
        return

    if try_build(cmd_gcc, "GCC (MinGW)"):
        print("\nDone!  Run:  python moto_sim_v5.py")
        return

    print()
    print("=" * 60)
    print("Build failed. Debug info:")
    print(f"  sys.prefix : {sys.prefix}")
    print(f"  lib_dir    : {lib_dir}")
    print(f"  lib exists : {os.path.exists(lib_dir)}")
    if os.path.exists(lib_dir):
        libs_found = [f for f in os.listdir(lib_dir) if f.endswith(".lib")]
        print(f"  .lib files : {libs_found}")
    print("=" * 60)
    sys.exit(1)

if __name__ == "__main__":
    main()
