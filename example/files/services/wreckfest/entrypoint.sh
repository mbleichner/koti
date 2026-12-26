#!/bin/sh -ex

# run X server as root
Xvfb :99 -screen 0 1024x768x24 &

exec gosu ubuntu bash -ex <<'EOF'
steamcmd +@sSteamCmdForcePlatformType windows +login anonymous +app_update 361580 validate +quit
cd "/home/ubuntu/.local/share/Steam/steamapps/common/Wreckfest Dedicated Server"
export DISPLAY=:99
mkdir -p /home/ubuntu/saves
exec wine Wreckfest_x64.exe -s server_config=/etc/wreckfest.conf --save-dir=/home/ubuntu/saves
EOF