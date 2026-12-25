@echo off
rem Sube el juego a Steam desde Windows. Guia completa: tienda\PUBLICAR-EN-STEAM.md, paso 7.
rem Antes: cambiar los numeros de ejemplo 9999990, 9999991 y 9999992 en los tres archivos .vdf de esta carpeta.
chcp 65001 >nul
setlocal
find "999999" "%~dp0app_build.vdf" >nul
if not errorlevel 1 goto ejemplo
find "999999" "%~dp0depot_windows.vdf" >nul
if not errorlevel 1 goto ejemplo
find "999999" "%~dp0depot_linux.vdf" >nul
if not errorlevel 1 goto ejemplo
if not exist "%~dp0..\..\dist\steam\windows\delpatioamarte.exe" goto falta
echo Arrastra steamcmd.exe hasta esta ventana y apreta Enter.
echo Esta en el SDK de Steamworks: tools\ContentBuilder\builder\steamcmd.exe
set "CMDS="
set /p CMDS=^> 
if not defined CMDS goto nohay
set CMDS=%CMDS:"=%
if exist "%CMDS%" goto subir
:nohay
echo No encuentro ese archivo.
goto fin
:subir
set "USU="
set /p USU=Usuario de la cuenta que sube: 
echo.
echo Ahora steamcmd te pide la clave. No se guarda en ningun archivo.
"%CMDS%" +login "%USU%" +run_app_build "%~dp0app_build.vdf" +quit
goto fin
:ejemplo
echo TODAVIA ESTAN LOS NUMEROS DE EJEMPLO.
echo Abri app_build.vdf, depot_windows.vdf y depot_linux.vdf con el Bloc de notas y cambialos por los tuyos.
goto fin
:falta
echo Falta la version armada en dist\steam. La crea: herramientas/empaquetar.sh todo --steam AppID
goto fin
:fin
echo.
pause
