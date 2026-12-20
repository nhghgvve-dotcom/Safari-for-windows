# Building the upstream WebKit Windows port

This guide follows the current upstream [Windows port documentation](https://docs.webkit.org/Ports/WindowsPort.html). Always check that page before building; WebKit's dependencies and commands can change.

## Scope

The first milestone is to build WebKit's own Windows port and launch its MiniBrowser test application. This is **not yet the Seafari browser shell** and does not turn Apple's proprietary Safari application into a Windows app.

The upstream Windows port is 64-bit only. Its documented graphics backend is Cairo and its network backend is libcurl.

## 1. Install the toolchain

Install Visual Studio with the **Desktop development with C++** workload. Enable Windows Developer Mode.

The upstream guide lists CMake, Perl, Python 3.11, Ruby, gperf, LLVM, Ninja, and Git. It currently warns that Python 3.12 has a compatibility problem.

The upstream guide provides this WinGet example (run in an elevated terminal):

```powershell
winget install --scope=machine --id Git.Git Kitware.CMake Ninja-build.Ninja Python.Python.3.11 RubyInstallerTeam.Ruby.3.2 ApacheFriends.Xampp.8.2 LLVM.LLVM
winget install --id GnuWin32.Gperf
```

The exact Visual Studio version and package availability may vary. Follow the official documentation if a package ID changes.

Configure Git line endings as the upstream guide recommends:

```powershell
git config --global core.autocrlf input
```

For test tooling, the upstream documentation also calls for:

```powershell
python -m pip install pywin32
```

## 2. Get the WebKit source

From the root of this repository:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\prepare-webkit.ps1
```

This clones the official source into `upstream/WebKit`. The WebKit checkout is intentionally not copied into this repository.

## 3. Open a WebKit command prompt

The upstream Windows build requires a configured Visual Studio x64 environment and paths for the WebKit libraries and tools. Follow the "WebKit command prompt" section of the official Windows port guide.

In particular, make sure the Visual Studio x64 compiler environment is active and that `clang-cl`, Perl, CMake, and the WebKit libraries are on PATH.

## 4. Build WebKit

From the WebKit source directory in the configured WebKit command prompt, use the upstream command:

```powershell
perl Tools/Scripts/build-webkit --release
```

For subsequent incremental builds, the upstream guide documents updating the Windows libraries and skipping the library update during the build:

```powershell
python Tools\Scripts\update-webkit-win-libs.py
perl Tools\Scripts\build-webkit --release --skip-library-update
```

A successful build prints `WebKit is now built`.

## 5. Run MiniBrowser

```powershell
.\WebKitBuild\Release\bin64\MiniBrowser.exe
```

MiniBrowser is the upstream WebKit test application. It is our first proof that the Windows WebKit build works.

## 6. Next engineering task

After MiniBrowser runs, investigate the Windows port's supported embedding interfaces and decide how to build an independent native browser shell. Do not assume that APIs available on Apple's macOS port are available on Windows.

## Troubleshooting

- Re-check the official toolchain list and confirm Python 3.11 is selected.
- Confirm Developer Mode is enabled for symlink creation.
- Confirm the Visual Studio x64 environment is active.
- Confirm LLVM/Clang and GnuWin32 gperf are on PATH.
- Follow the upstream documentation for library updates and build errors.

Official guide: https://docs.webkit.org/Ports/WindowsPort.html
