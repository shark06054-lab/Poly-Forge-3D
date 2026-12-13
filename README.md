# Poly Forge 3D (V-1)

**Poly Forge 3D (V-1)** is a Windows desktop 3D application packaged with a custom Inno Setup installer designed for clean deployments, safe reinstallations, complete removal, and proper desktop/Start Menu integration.

---

## Overview

Version `V-1` establishes the core application structure and a reliable Windows distribution workflow. Instead of leaving users with broken updates or locked files during reinstalls, the installer manages existing installations automatically and ensures shortcuts are created cleanly.

---

## Key Features

* **First Release (`V-1`):** Initial working build of **Poly Forge 3D** targeting Windows (`%APPDATA%\Poly Forge 3D\V-1`).
* **Interactive Reinstall / Uninstall Dialog:** Detects an existing installation on startup and offers three clear actions:
  * **Redownload** — stops running processes, clears old files, and installs a fresh copy.
  * **Delete** — terminates active processes, removes application files and shortcuts, and exits.
  * **Exit** — closes the installer immediately without changes.
* **Process & File-Lock Protection:** Terminates lingering application and Python runtime processes before file replacement or deletion to avoid `Access is denied` errors.
* **Shortcut & Icon Configuration:** Generates Desktop and Start Menu shortcuts linked to the application executable and icon (`icon.ico`).
* **Streamlined Setup Flow:** Disables unnecessary wizard prompts and avoids Restart Manager interruptions where custom cleanup is handled directly.

---

## Installation

1. Go to the **Releases** section of this repository and download the latest `V-1` installer executable.
2. Run the setup file.
3. If `V-1` is already installed, choose **Redownload**, **Delete**, or **Exit** in the prompt.
4. Launch **Poly Forge 3D V-1** from the Desktop or Start Menu shortcut.

---

## Project Structure

* `PolyForge3D.iss` — Inno Setup script defining installation paths, shortcuts, custom UI prompts, and process cleanup logic.
* `icon.ico` — Application and shortcut icon asset.
* `app_files/` — Application runtime files and assets packaged into the installation directory.
* `README.md` — Project documentation and release notes.

---

## Known Notes & Roadmap (`V-1` -> Next)

* **Current Status (`V-1`):** Core setup flow, reinstall/delete handling, process cleanup, and shortcut creation are functional.
* **Upcoming Improvements:** Expand 3D tool capabilities, refine UI/UX polish, and add automated release packaging for future versions.

---

## Contributing & Feedback

Issues, suggestions, and improvements for upcoming versions are welcome via repository **Issues** and **Pull Requests**.
