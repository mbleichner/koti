from inspect import cleandoc

from koti import *
from koti.utils.shell import shell


def desktop(nvidia: bool, autologin: bool, ms_fonts: bool) -> ConfigDict:
  return {
    Section("plasma desktop"): (
      Package("plasma-meta"),
      Package("archlinux-wallpaper"),
      Package("plasma-workspace-wallpapers"),
      Directory("/opt/gamma-icc-profiles", source = "files/gamma-icc-profiles.zip", mask = "r--"),
      Option("/etc/pacman.conf/NoExtract", "etc/xdg/autostart/org.kde.discover.notifier.desktop"),  # prevent startup of discover (KDE package manager)
    ),

    Section("applications"): (
      Package("code"),  # vscode
      Package("coolercontrol"),
      Package("dolphin"),
      Package("firefox"),
      Package("gimp"),
      Package("chromium"),
      Package("google-chrome"),  # AUR, needed for guacamole
      Package("obsidian"),
      Package("okular"),
      Package("spectacle"),
      Package("gwenview"),
      Package("kate"),
      Package("kcalc"),
      Package("kleopatra"),
      Package("kolourpaint"),
      Package("ksnip"),
      Package("libreoffice-fresh"),
      Package("pavucontrol"),
      Package("wiremix"),
      Package("konsole"),
      Package("ark"),
      Package("wine"),
      Package("telegram-desktop"),
      Package("gitkraken"),
      Package("cryptomator"),
      SystemdUnit("coolercontrold.service"),
    ),

    Section("desktop optimizations"): (
      File(
        "/etc/sysctl.d/70-cachyos-settings.conf",
        source = "https://raw.githubusercontent.com/CachyOS/CachyOS-Settings/refs/heads/master/usr/lib/sysctl.d/70-cachyos-settings.conf",
      ),
    ),

    Section("network-manager and wifi"): (
      Package("networkmanager"),
      Package("iwd"),
      Package("iw"),

      File("/etc/NetworkManager/NetworkManager.conf", content = cleandoc(f'''
        # Disable connectivity checks, so networks stay connected even without internet access
        [connectivity]
        uri=
        interval=0
        
        # Use iwd as default wifi backend (instead of wpa_supplicant) to avoid roaming hiccups
        [device]
        wifi.backend=iwd
      ''')),

      SystemdUnit("NetworkManager.service"),
      SystemdUnit("iwd.service"),
    ),

    Section("bluetooth"): (
      Package("bluez"),
      Package("bluez-utils"),
      SystemdUnit("bluetooth.service"),
    ),

    Section("fonts"): (
      Package("ttf-ms-win11-auto") if ms_fonts else None,
      Package("noto-fonts"),
      Package("noto-fonts-emoji"),
      Package("noto-fonts-extra"),
      Package("noto-fonts-cjk"),
    ),

    Section("video players, codecs, hardware decoding"): (
      Package("vlc"),
      Package("vlc-plugins-all"),
      Package("libva-utils"),
      Package("vdpauinfo") if nvidia else None,
      Package("libva-nvidia-driver") if nvidia else None,
    ),

    Section("display manager and auto-login"): (
      Package("greetd-tuigreet"),
      File("/etc/greetd/config.toml", content = cleandoc(f'''
        [terminal]
        vt = 2
  
        [default_session]
        user = "{tuigreet_session(autologin)["user"]}"
        command = "{tuigreet_session(autologin)["command"]}"
      ''')),
      SystemdUnit("greetd.service"),
    ),

    Section("wireplumber config"): PostHookScope(
      Package("wireplumber"),
      File("/home/manuel/.config/wireplumber/wireplumber.conf.d/prevent-messing-with-mic-volume.conf", owner = "manuel", content = cleandoc('''
        access.rules = [ {
          matches = [
            { application.process.binary = "chromium" }
            { application.process.binary = "chrome" }
            { application.process.binary = "firefox" }
            { application.process.binary = "msedge" }
          ]
          actions = { update-props = { default_permissions = "rx" } }
        } ]
      ''')),
      File("/home/manuel/.config/wireplumber/wireplumber.conf.d/priorities.conf", owner = "manuel", content = cleandoc('''
        monitor.alsa.rules = [
          # Alle Bluetooth Devices bekommen immer Prio 1010 zugewiesen und diese kann hier
          # aus bislang unerfindlichen Gründen nicht geändert werden
          { # Steelseries Game Channel
            matches = [ { node.name = "alsa_output.usb-SteelSeries_SteelSeries_Arctis_7-00.stereo-game" } ]
            actions = { update-props = { priority.driver = 1000, priority.session = 1000 } }
          }
          { # Steelseries Chat Channel
            matches = [ { node.name = "alsa_output.usb-SteelSeries_SteelSeries_Arctis_7-00.mono-chat" } ]
            actions = { update-props = { priority.driver = 900, priority.session = 900 } }
          }
        ]
      ''')),
      PostHook("restart wireplumber", execute = lambda: shell("systemctl --user -M manuel@ restart wireplumber"))
    ),

    Section("pycharm"): (
      Package("pycharm"),  # AUR
      *(blacklist_jetbrains_daemon(f) for f in Path("/home/manuel/.config/JetBrains").glob("PyCharm*/disabled_plugins.txt"))
    ),

    Section("misc python dev tools/libraries"): (
      Package("mypy"),
      Package("tk"),
      Package("python-uv"),
      Package("pyenv"),
      Package("kdiff3"),
      Package("quickemu"),  # koti testing
    ),
  }


class TuiGreetSession(TypedDict):
  user: str
  command: str


def tuigreet_session(autologin: bool) -> TuiGreetSession:
  if autologin:
    return {"user": "manuel", "command": "startplasma-wayland"}
  else:
    return {"user": "greeter", "command": "tuigreet -trc startplasma-wayland"}


# By default, PyCharm enables the "JetBrains OS Integration" plugin that runs jetbrainsd. This
# daemon seems to ignore SIGTERM, which delays shutdown until systemd kills it.
def blacklist_jetbrains_daemon(f: Path) -> File:
  content = f.read_text()
  if "com.intellij.platform.daemon" not in content.split():
    content = content.strip() + "\n" + "com.intellij.platform.daemon" + "\n"
  return File(filename = str(f.absolute()), content = content, owner = "manuel")
