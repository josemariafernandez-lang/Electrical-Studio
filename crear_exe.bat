@echo off
REM Genera un unico ejecutable portable (sin instalador) en dist\ElectricalStudio.exe
REM Requisitos: Python 3.9+ instalado en Windows (marca "tcl/tk" al instalar, viene por defecto).
REM Las ventanas de los dispositivos (devices.ct_mfs_win, devices.re7ml_win, devices.grt8_win, devices.grt8x1_win, devices.grt8k1_win, devices.erx20_win, devices.mcb10_win, devices.vg531t_win, devices.e5cn_win, devices.ch702_win, devices.h7cc_win, devices.pesaje_win, devices.rtd_win, devices.logo_win) se cargan por nombre: van como --hidden-import.
REM El icono del ejecutable (senal de riesgo electrico) es icono.ico, en esta misma carpeta.

py -m pip install --upgrade pyinstaller
py -m PyInstaller --onefile --noconsole --clean --icon icono.ico --hidden-import devices.ct_mfs_win --hidden-import devices.re7ml_win --hidden-import devices.grt8_win --hidden-import devices.grt8x1_win --hidden-import devices.grt8k1_win --hidden-import devices.erx20_win --hidden-import devices.mcb10_win --hidden-import devices.vg531t_win --hidden-import devices.e5cn_win --hidden-import devices.ch702_win --hidden-import devices.h7cc_win --hidden-import devices.pesaje_win --hidden-import devices.rtd_win --hidden-import devices.logo_win --name ElectricalStudio main.py

echo.
echo Listo: dist\ElectricalStudio.exe
pause
