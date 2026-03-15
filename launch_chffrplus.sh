#!/usr/bin/env bash

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null && pwd )"

source "$DIR/launch_env.sh"

function rk3588_init {
  # Set performance mode for NPU and DDR
  echo "performance" | sudo tee /sys/class/devfreq/fdab0000.npu/governor > /dev/null 2>&1 || true
  echo "performance" | sudo tee /sys/class/devfreq/dmc/governor > /dev/null 2>&1 || true
  
  # Ensure camera nodes are accessible
  sudo chmod 666 /dev/video*
  sudo chmod 666 /dev/media*
  sudo chmod 666 /dev/v4l-subdev*
}

function launch {
  # Remove orphaned git lock if it exists on boot
  [ -f "$DIR/.git/index.lock" ] && rm -f $DIR/.git/index.lock

  # handle pythonpath
  ln -sfn $(pwd) /data/pythonpath
  export PYTHONPATH="$PWD"

  # hardware specific init
  rk3588_init

  # write tmux scrollback to a file
  tmux capture-pane -pq -S-1000 > /tmp/launch_log

  # start manager
  cd system/manager
  if [ ! -f $DIR/prebuilt ]; then
    ./build.py
  fi
  ./manager.py

  # if broken, keep on screen error
  while true; do sleep 1; done
}

launch
