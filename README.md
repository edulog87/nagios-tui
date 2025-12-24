# Nagios TUI

A modern, powerful Terminal User Interface (TUI) for Nagios monitoring, built with Python and [Textual](https://textual.textualize.io/). It provides a fast, keyboard-centric way to monitor and manage your Nagios infrastructure directly from your terminal.

![Nagios TUI](img/nagios-tui-1.png)
> _The image shown has been anonymized using AI to protect sensitive data._

## What is Nagios?

**Nagios** is one of the most popular open-source monitoring systems in the world. It provides a comprehensive view of your entire IT infrastructure—including servers, networks, applications, and services. It monitors your systems for health and performance, alerting administrators when problems occur and notifying them when those problems are resolved.

While Nagios offers a robust web-based interface, many system administrators find themselves constantly switching between their terminal and a browser to check system status or acknowledge alerts.

## Why a TUI?

A **Terminal User Interface (TUI)** brings the power of Nagios directly into the sysadmin's natural habitat: the command line.

*   **Speed & Efficiency**: No heavy browser tabs. Navigate through thousands of services and hosts instantly using keyboard shortcuts.
*   **Context Staying**: If you are already troubleshooting a server via SSH, you can check the global status of your infrastructure without leaving your workspace.
*   **Low Resource Usage**: Ideal for jump hosts or management servers where graphical environments aren't available or desired.
*   **Productivity**: Perform complex actions (like scheduling downtime for a whole hostgroup or acknowledging multiple alerts) with just a few keystrokes.

## Key Features

Nagios TUI is designed for power users who need visibility and control.

### 🚀 Real-time Monitoring & Control
*   **Live Updates**: Get instant visibility into the status of your Hosts and Services.
*   **Actionable Commands**: Interact with Nagios directly. Force immediate checks, acknowledge problems, and manage downtimes (Schedule/Remove) without touching a mouse.

### 🔍 Advanced Search & Filtering
*   **Regex Power**: Use regular expressions to find specific services or hosts across your entire infrastructure.
*   **Status Filters**: Instantly isolate problems by filtering for `CRITICAL`, `WARNING`, `UNKNOWN`, or `DOWN` states using dedicated function keys.

### 📊 Comprehensive Views
*   **8 Specialized Tabs**: Organized navigation from high-level summaries to granular details.
*   **Drill-down Capabilities**: Start at a HostGroup level and dive deep into specific service metrics.
*   **Historical Archives**: Access notification logs and alert history with date-based navigation.

### 🎨 Modern Aesthetic
*   **Tokyo Night Theme**: A beautiful, high-contrast theme optimized for long hours of monitoring and perfect readability.

---

## Installation

Nagios TUI has been strictly tested and verified on **Ubuntu 24.04 LTS (Noble Numbat)**. While it should work on other Linux distributions with Python 3.10+, Ubuntu 24.04 is the officially supported platform.

### Prerequisites

*   **Python 3.10** or higher.
*   **Make** (for easy installation).
*   A running **Nagios** instance (Core or XI) with the JSON API enabled.

### Quick Installation (Global)

If you want to install Nagios TUI as a global binary on your system, you can use the provided `Makefile`. This will build a standalone executable and copy it to `/usr/local/bin`.

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/edulog87/nagios-tui.git
    cd nagios-tui
    ```

2.  **Install the binary**:
    ```bash
    sudo make install
    ```
    *Note: `sudo` is required to copy the binary to `/usr/local/bin`.*

3.  **Launch**:
    ```bash
    nagios-tui
    ```

### Alternative: Installation via Pip

If you prefer a standard Python installation:

1.  **Clone and enter directory**:
    ```bash
    git clone https://github.com/edulog87/nagios-tui.git
    cd nagios-tui
    ```

2.  **Create and activate a Virtual Environment**:
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install the package**:
    ```bash
    pip install .
    ```

4.  **Launch**:
    ```bash
    nagios-tui
    ```

### First Run & Setup

On your first run, Nagios TUI will automatically initialize its configuration environment by creating the file:
`~/.nagios-tui/config`

A **Setup Screen** will appear to help you configure your connection. You will need to provide your Nagios server URL and credentials.

---

## Configuration & API

### Nagios HTTP API (JSON CGI)
Nagios TUI is built for modern performance. It interacts with your Nagios instance exclusively through the **Nagios HTTP API (JSON CGIs)**. This ensures fast, structured data retrieval and broad compatibility with both Nagios Core and Nagios XI.

### Configuration File
Your settings are securely stored locally in:
`~/.nagios-tui/config` (YAML format)

This file is automatically created during the first launch with restrictive permissions (`0600`) to keep your credentials safe. You can modify your connection details, refresh intervals, and UI preferences directly in this file or via the in-app Setup screen.

## License

This project is licensed under the MIT License - see the `LICENSE` file for details.
