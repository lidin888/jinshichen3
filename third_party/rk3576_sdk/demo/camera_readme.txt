Tools needed:
1. Development board
2.adb
3. Data cable

Operation process:
1. The development board is connected to the computer through the data cable of the type-c interface.
2. Power on the development board and enter the Android system (note: after entering the Android system, the computer needs to recognize the ADB device)
3. Open the command prompt. You need to use the adb command. Enter the commands in the command prompt in the following order.
   3.1 adb root
   3.2 adb remount
   3.3 The path where the adb push file is located\cam_board_double_ov13850_back_back.xml /system/etc/cam_board.xml
   3.4 adb shell
   3.5 chmod 0644 /system/etc/cam_board.xml
4. Restore factory settings

Note:
1. In 3.3 above, both ov13850 are changed to rear-mounted
   If you want to change two ov13850 to one front and one rear, you need to replace the command in 2.3 with the following:
   The path where the adb push file is located\cam_board_double_ov13850_back_front.xml /system/etc/cam_board.xml
2. If you are not familiar with the basic use of adb commands, please refer to Baidu