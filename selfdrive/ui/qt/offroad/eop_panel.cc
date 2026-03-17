#include "selfdrive/ui/qt/offroad/eop_panel.h"

#include <cstdlib>

#include "selfdrive/ui/qt/widgets/controls.h"
#include "selfdrive/ui/qt/widgets/input.h"
#include "system/hardware/hw.h"

void EopPanel::add_lateral_toggles() {
  std::vector<std::tuple<QString, QString, QString>> toggle_defs{
      {
          "",
          QString::fromUtf8("🐍 ") + tr("Lateral Ctrl"),
          "",
      },
      {
          "EOPLatALCC",
          tr("Adaptive Lane Centering Control (ALCC)"),
          tr("Keeps lateral control active when cruise main is available."
             "\nALCC can optionally run without cruise and stay active at a "
             "stop."),
      },
      {"EOPLatRoadEdgeDetection", tr("Road Edge Detection (RED)"),
       tr("Block lane change assist when the system detects the road "
          "edge.\nNOTE: This will show 'Car Detected in Blindspot' warning.")},
      {
          "EOPALCCAllowAlways",
          tr("ALCC in Laneless / No Cruise"),
          tr("Allow ALCC to remain active even when cruise main is unavailable."
             "\nUseful for platforms without a dedicated LKAS button."),
      },
      {
          "EOPALCCHoldAtStandstill",
          tr("ALCC Hold at Standstill"),
          tr("Keep lateral torque active while stopped if ALCC is engaged."),
      },
      {
          "EOPDLPCurvesEnabled",
          tr("Dynamic Lane Profile Curve Assist"),
          tr("When using AUTO lane profile, pre-emptively switch to laneless "
             "for upcoming tight curves."),
      },
      {
          "EOPLCAControllerEnabled",
          tr("Lane Change Assistant (LCA)"),
          tr("Enhanced lane change coordination with multi-camera blind spot "
             "detection.\nProvides improved safety during lane "
             "changes.\nDisabled by default for upstream compatibility."),
      },
      {
          "EOPSOCControllerEnabled",
          tr("Smart Offset Control (SOC)"),
          tr("Intelligent lateral positioning based on surrounding "
             "vehicles.\nUses multi-camera fusion for optimal lane "
             "positioning.\nDisabled by default for upstream compatibility."),
      },
      {
          "EOPREDEnabled",
          tr("Road Edge Detection (RED)"),
          tr("Advanced road edge detection for enhanced lane keeping "
             "safety.\nUses multi-sensor fusion (vision + YOLO + stereo).\n"
             "Only active in Laneless mode."),
      },
      {
          "EOPLCAGapEvalEnabled",
          tr("LCA Gap Evaluation"),
          tr("Only change lanes when safe gap detected using radar/vision.\n"
             "Evaluates gap size and closing speed before lane change."),
      },
      {
          "EOPLCABSMEnabled",
          tr("LCA Use Vehicle BSM"),
          tr("Use vehicle's blind spot monitoring if available.\n"
             "Integrates CAN BSM signals with camera-based detection."),
      },
      {
          "EOPAutoLaneChange",
          tr("Auto Lane Change"),
          tr("Enable automatic lane changes when turn signal is activated."),
      },
      {
          "EOPOneLaneChange",
          tr("One Lane Change Only"),
          tr("Limit to one lane change per turn signal activation for safety."),
      },
  };
  auto lca_speed_toggle = new ParamSpinBoxControl(
      "EOPLatLCASpeed", tr("Lane Change Assist (LCA) Speed:"),
      tr("Off = Disable Lane Change Assist"), "", 0, 160, 5, tr(" km/h"),
      tr("Off"));
  auto alcc_brake_mode = new ButtonParamControl(
      "EOPALCCBrakeMode", QString::fromUtf8("　") + tr("ALCC Brake Behaviour"),
      tr("Choose how ALCC responds when the brake pedal is pressed."
         "\nMaintain - keep steering active."
         "\nPause - hold steering until the brake is released."
         "\nDisengage - fully release ALCC when braking."),
      "", {tr("Maintain"), tr("Pause"), tr("Disengage")});
  auto dlat_mode_control = new ButtonParamControl(
      "EOPDLATMode", QString::fromUtf8("　") + tr("Dynamic Lateral Profile"),
      tr("Select which lane planner to run:"
         "\nLaneful - always use lane lines."
         "\nAuto - switch automatically using DLat heuristics."
         "\nLaneless - always use end-to-end laneless planner."),
      "", {tr("Laneful"), tr("Auto"), tr("Laneless")});

  // Auto Lane Change controls
  auto auto_lane_change_toggle = new ParamControl(
      "EOPAutoLaneChange", tr("Auto Lane Change"),
      tr("Enable automatic lane changes when turn signal is activated."), "",
      this);
  lane_change_delay_slider = new ParamDoubleSpinBoxControl(
      "EOPLaneChangeDelay", tr("Lane Change Delay:"),
      tr("Delay before executing lane change after turn signal activation."),
      "", 0.5, 5.0, 0.1, tr(" s"), tr(""));
  minimum_lane_width_slider = new ParamDoubleSpinBoxControl(
      "EOPMinimumLaneWidth", tr("Minimum Lane Width:"),
      tr("Minimum lane width required for lane change assist."), "", 2.0, 4.0,
      0.1, tr(" m"), tr(""));
  auto one_lane_change_toggle = new ParamControl(
      "EOPOneLaneChange", tr("One Lane Change Only"),
      tr("Limit to one lane change per turn signal activation for safety."), "",
      this);

  QWidget *label = nullptr;
  bool has_toggle = false;

  for (auto &[param, title, desc] : toggle_defs) {
    if (param.isEmpty()) {
      label = new LabelControl(title, "");
      addItem(label);
      addItem(lca_speed_toggle);
      addItem(alcc_brake_mode);
      addItem(dlat_mode_control);
      addItem(auto_lane_change_toggle);
      addItem(lane_change_delay_slider);
      addItem(minimum_lane_width_slider);
      addItem(one_lane_change_toggle);
      has_toggle = true;
      continue;
    }

    has_toggle = true;
    auto toggle = new ParamControl(param, title, desc, "", this);
    bool locked = params.getBool((param + "Lock").toStdString());
    toggle->setEnabled(!locked);
    addItem(toggle);
    toggles[param.toStdString()] = toggle;
  }

  // If no toggles were added, hide the label
  if (!has_toggle && label) {
    label->hide();
  }
}

void EopPanel::add_enhanced_perception_toggles() {
  std::vector<std::tuple<QString, QString, QString>> toggle_defs{
      {
          "",
          QString::fromUtf8("🔍 ") + tr("Enhanced Perception"),
          "",
      },
      {
          "EOPStereoEnabled",
          tr("Stereo Depth Perception"),
          tr("Enable stereo vision for 3D object detection and depth "
             "estimation.\nEssential for accurate distance and height "
             "measurements.\nDisabled by default for upstream compatibility."),
      },
      {
          "EOPLeftCameraEnabled",
          tr("Forward Left Camera Helper"),
          tr("Optional forward-left helper camera for lane change "
             "suggestions.\nBlind-spot logic uses radar; camera assists only "
             "when available."),
      },
      {
          "EOPRightCameraEnabled",
          tr("Forward Right Camera Helper"),
          tr("Optional forward-right helper camera for lane change "
             "suggestions.\nBlind-spot logic uses radar; camera assists only "
             "when available."),
      },
      {
          "EOPSideCamerasSwapped",
          tr("Swap Left/Right Cameras"),
          tr("Enable if side cameras are physically installed swapped.\n"
             "This corrects the data output without rewiring."),
      },
      {
          "EOPGridEnabled",
          tr("Spatial Mapping (gridd)"),
          tr("Enable occupancy grid mapping for spatial awareness.\nCreates "
             "cost map for path planning and obstacle avoidance.\nUses stereo "
             "depth from v4l2d, SceneSeg on NPU Core 1, and optional PP-LiteSeg "
             "on AX650N PCIe.\nDisabled by default for upstream compatibility."),
      },
  };

  QWidget *label = nullptr;
  bool has_toggle = false;

  for (auto &[param, title, desc] : toggle_defs) {
    if (param.isEmpty()) {
      label = new LabelControl(title, "");
      addItem(label);
      continue;
    }

    has_toggle = true;
    auto toggle = new ParamControl(param, title, desc, "", this);
    bool locked = params.getBool((param + "Lock").toStdString());
    toggle->setEnabled(!locked);
    addItem(toggle);
    toggles[param.toStdString()] = toggle;
  }

  // If no toggles were added, hide the label
  if (!has_toggle && label) {
    label->hide();
  }
}

void EopPanel::add_enhanced_controllers_section() {
  bool has_stereo = params.getBool("EOPStereoEnabled");

  addItem(new LabelControl(QString::fromUtf8("🔮 ") + tr("Enhanced Controllers (Stereo Required)"), ""));

  if (!has_stereo) {
    addItem(new LabelControl(tr("Stereo cameras not detected. Enhanced features unavailable."), ""));
  }

  // ELAT Toggle
  auto elat_toggle = new ParamControl(
      "EOPELATEnabled",
      tr("Enhanced Lateral (ELAT)"),
      tr("Stereo-based lateral obstacle avoidance.\n"
         "Uses 3D depth to detect and avoid obstacles in adjacent lanes."),
      "", this);
  elat_toggle->setEnabled(has_stereo);
  addItem(elat_toggle);
  toggles["EOPELATEnabled"] = elat_toggle;

  // ELON Toggle
  auto elon_toggle = new ParamControl(
      "EOPELONEnabled",
      tr("Enhanced Longitudinal (ELON)"),
      tr("Stereo-based surface-aware speed control.\n"
         "Detects road surface conditions and adjusts speed accordingly."),
      "", this);
  elon_toggle->setEnabled(has_stereo);
  addItem(elon_toggle);
  toggles["EOPELONEnabled"] = elon_toggle;

  // AEB Toggle (with warning)
  auto aeb_toggle = new ParamControl(
      "EOPAEBEnabled",
      tr("Automatic Emergency Braking (AEB)"),
      tr("⚠️ SAFETY-CRITICAL: Requires extensive testing.\n"
         "Stereo-based emergency braking for urban environments.\n"
         "Disabled by default - enable only after validation."),
      "", this);
  aeb_toggle->setEnabled(has_stereo);
  addItem(aeb_toggle);
  toggles["EOPAEBEnabled"] = aeb_toggle;
}

void EopPanel::add_longitudinal_toggles() {
  std::vector<std::tuple<QString, QString, QString>> toggle_defs{
      {
          "",
          QString::fromUtf8("🐍 ") + tr("Longitudinal Ctrl"),
          "",
      },
      {
          "EOPLonExtRadar",
          tr("Use External Radar"),
          tr("See https://github.com/eFiniLan/openpilot-ext-radar-addon for "
             "more information."),
      },
      {
          "EOPDLONEnabled",
          tr("Dynamic Longitudinal Profile (DLon)"),
          tr("Intelligently switch between Chill and Experimental "
             "longitudinal modes on the fly."),
      },
      {
          "EOPVTSCEnabled",
          tr("Vision Turn Speed Control (VTSC)"),
          tr("Slow down for upcoming curves (0-250m) using vision data."),
      },
      {
          "EOPMTSCEnabled",
          tr("Map Turn Speed Control (MTSC)"),
          tr("Slow down for upcoming curves (250-500m) using OSM data."),
      },
      {
          "EOPMapdEnabled",
          tr("Enable Map Daemon (MAPD)"),
          tr("Runs the background process to fetch OSM curvature data."),
      },
      {
          "EOPNavEnabled",
          tr("Enable Navigation (NAVD)"),
          tr("Connect to mobile app (HERE/Mapbox) via BLE for route data."),
      },
      {
          "EOPTLSCEnabled",
          tr("Traffic Light Speed Control (TLSC)"),
          tr("Automatically reduce speed when approaching yellow or red "
             "traffic lights.\nOnly engages when NO lead vehicle is present to "
             "avoid rear-ending.\nUses comfortable deceleration for passenger "
             "safety."),
      },
      {
          "EOPMSLCEnabled",
          tr("Map Speed Limit Control (MSLC)"),
          tr("Automatically adjust speed based on posted speed limits from OSM."),
      },
      {
          "EOPTJAEnabled",
          tr("Traffic Jam Assist Ramp"),
          tr("Limit acceleration after every stop to keep gaps tight.\nCapped "
             "at 0.25→1.2 m/s² over the first 2 seconds before returning to "
             "normal cruise."),
      },
  };

  QWidget *label = nullptr;
  bool has_toggle = false;

  for (auto &[param, title, desc] : toggle_defs) {
    if (param.isEmpty()) {
      label = new LabelControl(title, "");
      addItem(label);
      continue;
    }
    if (param == "EOPLonExtRadar" && !vehicle_has_radar_unavailable) {
      continue;
    }
    if (param == "EOPDLONEnabled" && !vehicle_has_long_ctrl) {
      continue;
    }

    has_toggle = true;
    auto toggle = new ParamControl(param, title, desc, "", this);
    bool locked = params.getBool((param + "Lock").toStdString());
    toggle->setEnabled(!locked);
    addItem(toggle);
    toggles[param.toStdString()] = toggle;
  }

  // Add TSC lateral acceleration slider
  tsc_lat_accel_toggle = new ParamDoubleSpinBoxControl(
      "EOPTSCTargetLatAccel",
      QString::fromUtf8("　") + tr("TSC Target Lateral Acceleration:"),
      tr("Maximum comfortable lateral acceleration for curve speed "
         "control.\nSelf-calibrates from your driving style. Lower = more "
         "cautious. Higher = sportier."),
      "", 1.0, 2.5, 0.1, tr(" m/s²"), tr(""));
  addItem(tsc_lat_accel_toggle);

  auto tja_hold_control = new ParamSpinBoxControl(
      "EOPTJAMaxHoldMinutes",
      QString::fromUtf8("　") + tr("Traffic Jam Assist Hold Timer:"),
      tr("Maximum time TJA will auto-manage standstill resume before requiring "
         "driver input.\n"
         "Range: 2–20 minutes, adjustable in 2-minute increments."),
      "", 2, 20, 2, tr(" min"), tr(""));
  addItem(tja_hold_control);

  // MSLC Offset Controls
  auto mslc_offset_pct = new ParamSpinBoxControl(
      "EOPMSLCOffsetPercent",
      QString::fromUtf8("　") + tr("MSLC Offset (%):"),
      tr("Percentage above posted speed limit.\n0 = Exact limit, 10 = 10% above."),
      "", 0, 20, 1, tr("%"), tr(""));
  addItem(mslc_offset_pct);

  auto mslc_offset_fixed = new ParamSpinBoxControl(
      "EOPMSLCOffsetFixed",
      QString::fromUtf8("　") + tr("MSLC Fixed Offset:"),
      tr("Fixed km/h above posted speed limit."),
      "", 0, 20, 1, tr(" km/h"), tr(""));
  addItem(mslc_offset_fixed);

  // Navigation Source Selector
  auto nav_source = new ButtonParamControl(
      "EOPNavSource", QString::fromUtf8("　") + tr("Navigation Source"),
      tr("Select navigation provider for route data.\n"
         "None - Disable navigation.\n"
         "HERE - Use HERE WeGo app.\n"
         "Mapbox - Use Mapbox navigation."),
      "", {tr("None"), tr("HERE"), tr("Mapbox")});
  addItem(nav_source);

  // If no toggles were added, hide the label
  if (!has_toggle && label) {
    label->hide();
  }
}

void EopPanel::add_ui_toggles() {
  std::vector<std::tuple<QString, QString, QString>> toggle_defs{
      {
          "",
          QString::fromUtf8("🐍 ") + tr("UI"),
          "",
      },
      {
          "EOPUIRadarTracks",
          tr("Display Radar Tracks"),
          "",
      },
      {
          "EOPUIRainbow",
          tr("Rainbow Driving Path"),
          tr("Why not?"),
      },
      {
          "EOPUIDisplayMode",
          tr("UI Display Mode"),
          tr("Advanced UI display mode with enhanced visualizations."),
      },
  };
  auto hide_hud = new ParamSpinBoxControl(
      "EOPUIHideHudSpeedKph", tr("Hide HUD When Moves above:"),
      tr("To prevent screen burn-in, hide Speed, MAX Speed, and Steering/DM "
         "Icons when the car moves.\nOff = Stock Behavior"),
      "", 0, 120, 5, tr(" km/h"), tr("Off"));

  QWidget *label = nullptr;
  bool has_toggle = false;

  for (auto &[param, title, desc] : toggle_defs) {
    if (param.isEmpty()) {
      label = new LabelControl(title, "");
      addItem(label);
      addItem(hide_hud);
      has_toggle = true;
      continue;
    }
    if (param == "EOPUIRadarTracks" && !vehicle_has_long_ctrl) {
      continue;
    }

    has_toggle = true;
    auto toggle = new ParamControl(param, title, desc, "", this);
    bool locked = params.getBool((param + "Lock").toStdString());
    toggle->setEnabled(!locked);
    addItem(toggle);
    toggles[param.toStdString()] = toggle;
  }

  // If no toggles were added, hide the label
  if (!has_toggle && label) {
    label->hide();
  }
}

void EopPanel::add_car_adaptive_toggles() {
  addItem(new LabelControl(tr("🔧 Car Adaptive Tuning (CAT)"),
                           tr("Learns and corrects steer ratio and stiffness from real driving data.")));

  auto cat_toggle = new ParamControl(
      "EOPCATEnabled",
      tr("Enable Car Adaptive Tuning"),
      tr("CAT observes liveParameters while driving and applies a smoothed steer "
         "ratio / stiffness correction. Confidence builds after ~30 valid samples "
         "(speed > 18 km/h, steering angle < 45°). Persist across reboots after 60 samples."),
      "", this);
  addItem(cat_toggle);
  toggles["EOPCATEnabled"] = cat_toggle;

  auto cat_manual_sr_toggle = new ParamControl(
      "EOPCATManualSREnabled",
      tr("Use Manual Steer Ratio Override"),
      tr("Disables adaptive learning and uses the fixed value below. "
         "Useful for vehicles where the learned ratio is unstable."),
      "", this);
  addItem(cat_manual_sr_toggle);
  toggles["EOPCATManualSREnabled"] = cat_manual_sr_toggle;

  auto cat_manual_sr_value = new ParamDoubleSpinBoxControl(
      "EOPCATManualSR", tr("Manual Steer Ratio"),
      tr("Fixed steer ratio applied when 'Use Manual Steer Ratio Override' is enabled."),
      "", 5.0, 30.0, 0.1, " SR");
  addItem(cat_manual_sr_value);
}

void EopPanel::add_recording_controls() {
  auto ensure_param = [&](const std::string &key, const std::string &val) {
    if (params.get(key).empty()) {
      params.put(key, val);
    }
  };
  auto ensure_bool = [&](const std::string &key, bool val) {
    if (params.get(key).empty()) {
      params.putBool(key, val);
    }
  };

  ensure_bool("EOPRecordEnabled", true);

  addItem(new LabelControl(tr("📹 Recording"),
                           tr("Enable or disable on-road recording")));

  recorders_toggle = new ParamControl(
      "EOPRecordEnabled", tr("Enable On-Road Recording"),
      tr("When enabled and storage is present, loopd/crashd/snapd run "
         "automatically while on-road."),
      "", this);
  addItem(recorders_toggle);
}

void EopPanel::add_gps_rtk_toggles() {
  addItem(new LabelControl(tr("🛰 GPS / RTK Corrections"),
                           tr("RK3576 only. Requires u-blox ZED-F9P-04B on UART7 "
                              "and an NTRIP-capable internet connection for RTK Fixed mode.")));

  auto rtk_toggle = new ParamControl(
      "EOPRTKEnabled",
      tr("Enable RTK GPS"),
      tr("Activate centimeter-level positioning via u-blox ZED-F9P-04B.\n"
         "Baud is auto-negotiated from 38400 (factory) to 115200 on boot.\n"
         "RK3576 platform only."),
      "", this);
  addItem(rtk_toggle);
  toggles["EOPRTKEnabled"] = rtk_toggle;

  auto ntrip_toggle = new ParamControl(
      "EOPNTRIPEnabled",
      tr("Enable NTRIP Corrections"),
      tr("Connect to an NTRIP caster to receive RTCM3.3 differential corrections.\n"
         "Corrections are fed to UART2 of the ZED-F9P to achieve RTK Fixed mode."),
      "", this);
  addItem(ntrip_toggle);
  toggles["EOPNTRIPEnabled"] = ntrip_toggle;

  // NTRIP Caster — shows current value; opens keyboard dialog on press
  auto ntrip_caster_btn = new ButtonControl(
      tr("NTRIP Caster"),
      tr("SET"),
      tr("Hostname or IP address of the NTRIP caster (e.g. rtk2go.com)."));
  QObject::connect(ntrip_caster_btn, &ButtonControl::clicked, [=]() {
    const QString current = QString::fromStdString(params.get("EOPNTRIPCaster"));
    const QString val = InputDialog::getText(tr("NTRIP Caster"), this,
                                             tr("Hostname or IP (e.g. rtk2go.com)"),
                                             false, -1, current);
    if (!val.isNull())
      params.put("EOPNTRIPCaster", val.toStdString());
  });
  addItem(ntrip_caster_btn);

  // NTRIP Port
  auto ntrip_port = new ParamSpinBoxControl(
      "EOPNTRIPPort", tr("NTRIP Port"),
      tr("TCP port of the NTRIP caster. Default: 2101."),
      "", 1, 65535, 1, "");
  addItem(ntrip_port);

  // NTRIP Mountpoint
  auto ntrip_mount_btn = new ButtonControl(
      tr("NTRIP Mountpoint"),
      tr("SET"),
      tr("Mountpoint name on the NTRIP caster (e.g. NEAREST or MSM4)."));
  QObject::connect(ntrip_mount_btn, &ButtonControl::clicked, [=]() {
    const QString current = QString::fromStdString(params.get("EOPNTRIPMount"));
    const QString val = InputDialog::getText(tr("NTRIP Mountpoint"), this,
                                             tr("e.g. NEAREST or MSM4"),
                                             false, -1, current);
    if (!val.isNull())
      params.put("EOPNTRIPMount", val.toStdString());
  });
  addItem(ntrip_mount_btn);
}

void EopPanel::add_device_toggles() {
  std::vector<std::tuple<QString, QString, QString>> toggle_defs{
      {
          "",
          QString::fromUtf8("🐍 ") + tr("Device"),
          "",
      },
      {
          "EOPDeviceIsRhd",
          tr("Enable Right-Hand Drive Mode"),
          tr("Allow openpilot to obey right-hand traffic conventions on right "
             "driver seat."),
      },
      {
          "EOPDeviceBeep",
          tr("Enable Beep (Warning)"),
          "",
      }};
  std::vector<QString> audible_alert_mode_texts{tr("Std."), tr("Warning"),
                                                tr("Off")};
  ButtonParamControl *audible_alert_mode_setting = new ButtonParamControl(
      "EOPDeviceAudibleAlertMode", tr("Audible Alert Mode"),
      tr("Warning - Only emits sound when there is a warning.\nOff - Does not "
         "emit any sound at all."),
      "", audible_alert_mode_texts);

  auto auto_shutdown_toggle = new ParamSpinBoxControl(
      "EOPDeviceAutoShutdownIn", tr("Auto Shutdown In:"),
      tr("0 mins = Immediately"), "", -5, 300, 5, tr(" mins"), tr("Off"));

  QWidget *label = nullptr;
  bool has_toggle = false;

  for (auto &[param, title, desc] : toggle_defs) {
    if (param.isEmpty()) {
      label = new LabelControl(title, "");
      addItem(label);
      addItem(auto_shutdown_toggle);
      has_toggle = true;
      continue;
    }

    has_toggle = true;
    auto toggle = new ParamControl(param, title, desc, "", this);
    bool locked = params.getBool((param + "Lock").toStdString());
    toggle->setEnabled(!locked);
    addItem(toggle);
    toggles[param.toStdString()] = toggle;
  }
  addItem(audible_alert_mode_setting);
  has_toggle = true;

  // If no toggles were added, hide the label
  if (!has_toggle && label) {
    label->hide();
  }
}

EopPanel::EopPanel(SettingsWindow *parent) : ListWidget(parent) {
  is_metric = params.getBool("IsMetric");
  auto cp_bytes = params.get("CarParamsPersistent");
  if (!cp_bytes.empty()) {
    AlignedBuffer aligned_buf;
    capnp::FlatArrayMessageReader cmsg(
        aligned_buf.align(cp_bytes.data(), cp_bytes.size()));
    cereal::CarParams::Reader CP = cmsg.getRoot<cereal::CarParams>();
    brand = QString::fromStdString(CP.getBrand());
    vehicle_has_long_ctrl = hasLongitudinalControl(CP);
    vehicle_has_radar_unavailable = CP.getRadarUnavailable();
  }

  add_lateral_toggles();
  add_longitudinal_toggles();
  add_enhanced_perception_toggles();
  add_enhanced_controllers_section();
  add_car_adaptive_toggles();
  add_gps_rtk_toggles();
  add_ui_toggles();
  add_device_toggles();
  add_recording_controls();

  fs_watch = new ParamWatcher(this);
  QObject::connect(fs_watch, &ParamWatcher::paramChanged,
                   [=](const QString &param_name, const QString &param_value) {
                     updateStates();
                   });

  connect(uiState(), &UIState::offroadTransition, [=](bool offroad) {
    is_onroad = !offroad;
    updateStates();
  });

  updateStates();
}

void EopPanel::showEvent(QShowEvent *event) { updateStates(); }

void EopPanel::updateStates() {
  // do fs_watch here
  fs_watch->addParam("EOPLatLCASpeed");
  fs_watch->addParam("EOPLonExtRadar");
  fs_watch->addParam("EOPDLONEnabled");
  fs_watch->addParam("EOPDLONMode");
  fs_watch->addParam("EOPDLATMode");
  fs_watch->addParam("EOPVTSCEnabled");
  fs_watch->addParam("EOPMTSCEnabled");
  fs_watch->addParam("EOPMapdEnabled");
  fs_watch->addParam("EOPNavEnabled");

  if (!isVisible()) {
    return;
  }

  // do state change logic here
  if (vehicle_has_long_ctrl) {
  }

  // Show/hide TSC lateral acceleration slider based on toggle state
  tsc_lat_accel_toggle->setVisible(params.getBool("EOPVTSCEnabled") || params.getBool("EOPMTSCEnabled"));

  // Add enhanced perception parameters to watcher
  fs_watch->addParam("EOPStereoEnabled");
  fs_watch->addParam("EOPLeftCameraEnabled");
  fs_watch->addParam("EOPRightCameraEnabled");
  fs_watch->addParam("EOPSideCamerasSwapped");
  fs_watch->addParam("EOPTrackEnabled");
  fs_watch->addParam("EOPPredictEnabled");
  fs_watch->addParam("EOPGridEnabled");
  fs_watch->addParam("EOPGroundEnabled");
  fs_watch->addParam("EOPLCAControllerEnabled");
  fs_watch->addParam("EOPSOCControllerEnabled");
  fs_watch->addParam("EOPRedControllerEnabled");
  fs_watch->addParam("EOPPlateEnabled");

  // Add missing UI and lateral controls to watcher
  fs_watch->addParam("EOPAutoLaneChange");
  fs_watch->addParam("EOPLaneChangeDelay");
  fs_watch->addParam("EOPMinimumLaneWidth");
  fs_watch->addParam("EOPOneLaneChange");
  fs_watch->addParam("EOPUIDisplayMode");

  // Add MSLC and navigation parameters
  fs_watch->addParam("EOPMSLCEnabled");
  fs_watch->addParam("EOPMSLCOffsetPercent");
  fs_watch->addParam("EOPMSLCOffsetFixed");
  fs_watch->addParam("EOPNavSource");

  // Add enhanced controllers parameters
  fs_watch->addParam("EOPELATEnabled");
  fs_watch->addParam("EOPELONEnabled");
  fs_watch->addParam("EOPAEBEnabled");

  // Add LCA additional parameters
  fs_watch->addParam("EOPLCAGapEvalEnabled");
  fs_watch->addParam("EOPLCABSMEnabled");
  fs_watch->addParam("EOPREDEnabled");

  // RTK GPS parameters
  fs_watch->addParam("EOPRTKEnabled");
  fs_watch->addParam("EOPNTRIPEnabled");
}

void EopPanel::expandToggleDescription(const QString &param) {
  toggles[param.toStdString()]->showDescription();
}
