#pragma once

#include "selfdrive/ui/qt/offroad/settings.h"

class CameraRadarPanel : public ListWidget {
  Q_OBJECT
public:
  explicit CameraRadarPanel(SettingsWindow *parent);

private:
  Params params;
};
