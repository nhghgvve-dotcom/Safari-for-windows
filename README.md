# Safari for Windows — WebKit Porting Project

An independent engineering project to bring a WebKit-based browser experience to Windows.

> **Important:** This project is not Apple's Safari, does not contain Apple's proprietary Safari application code, and is not affiliated with Apple. The goal is to build against the publicly available WebKit project and develop an independent Windows browser shell.

## Project direction

We are deliberately **not** using Electron or Chromium as the browser engine.

- **Engine:** WebKit (upstream source: https://github.com/WebKit/WebKit)
- **Target:** 64-bit Windows
- **Initial milestone:** build and run the upstream WebKit Windows port / MiniBrowser on a Windows development machine.
- **Later milestone:** develop an independent Windows browser application around supported WebKit APIs, then implement browser features and a Safari 26-inspired interface.

## Reality check

Apple's complete Safari application and several Safari-specific services are proprietary. WebKit is open source, but WebKit is not the complete Safari app. A true port therefore means building a new Windows application using WebKit—not copying Apple's private Safari source or redistributing Apple's assets.

The upstream WebKit documentation describes its Windows port as a development/testing port. It is 64-bit only and uses Cairo for graphics and libcurl for networking. We must validate which embedding APIs and features are usable before promising a production browser.

## Repository contents

- `scripts/prepare-webkit.ps1` — clones or updates the upstream WebKit source into an ignored `upstream/WebKit` folder.
- [Windows build guide](docs/BUILDING-WINDOWS.md) — follows the current official WebKit build instructions.
- [Project license](LICENSE) — applies to project-owned code only, not the separately licensed WebKit source.

## Upstream references

- [WebKit source](https://github.com/WebKit/WebKit)
- [WebKit Windows port build instructions](https://docs.webkit.org/Ports/WindowsPort.html)
- [WebKit overview and contribution guide](https://docs.webkit.org/)

## Development environment

The upstream Windows instructions currently call for:

- 64-bit Windows
- Visual Studio with **Desktop development with C++**
- CMake and Ninja
- Python 3.11 (the documentation warns about Python 3.12 compatibility)
- Perl, Ruby, LLVM/Clang, Git, and gperf
- Windows Developer Mode for symlink support

See [docs/BUILDING-WINDOWS.md](docs/BUILDING-WINDOWS.md) and the upstream Windows port documentation for the current dependency list and commands. Tool requirements can change as WebKit evolves.

## Roadmap

### Phase 0 — Establish the port
- [x] Create this project repository
- [x] Document the Windows toolchain and build procedure
- [x] Add a script to prepare an upstream WebKit checkout
- [ ] Pin an upstream WebKit revision for reproducible builds
- [ ] Build upstream WebKit's Windows port
- [ ] Launch and test MiniBrowser

### Phase 1 — Windows browser shell
- [ ] Select a supported WebKit embedding approach
- [ ] Create a native Windows application shell
- [ ] Connect navigation, loading, history, and back/forward
- [ ] Add tabs and address/search UI

### Phase 2 — Browser features
- [ ] Bookmarks and reading list
- [ ] Downloads
- [ ] Private windows and profile isolation
- [ ] Settings and permissions
- [ ] Security and compatibility testing

### Phase 3 — Interface
- [ ] Safari 26-inspired layout and interactions
- [ ] Light and dark appearances
- [ ] Golden Gate desktop visual integration
- [ ] Accessibility and keyboard shortcuts

## Licensing

WebKit contains components under multiple open-source licenses. Any WebKit source incorporated or modified in this project must retain its applicable license and notices. The [MIT license](LICENSE) applies only to original code in this repository. Do not copy Apple's proprietary Safari code, icons, fonts, or other assets.

## Status

**Early setup.** No Windows browser executable is produced yet. The first objective is a reproducible build of the upstream WebKit Windows port.
