# Compilacion para Linux que corre en distribuciones viejas (glibc 2.28 en adelante: Debian 10, Ubuntu 18.10, Steam Deck).
# El compilador y las cabeceras los baja herramientas/compilador_linux.sh; la carpeta va en la variable IGNIS_COMPAT.
if(NOT DEFINED ENV{IGNIS_COMPAT})
  message(FATAL_ERROR "Falta la variable IGNIS_COMPAT (carpeta que dejo herramientas/compilador_linux.sh)")
endif()
set(IG_COMPAT "$ENV{IGNIS_COMPAT}")
set(CMAKE_C_COMPILER "${IG_COMPAT}/bin/x86_64-conda-linux-gnu-gcc")
set(CMAKE_CXX_COMPILER "${IG_COMPAT}/bin/x86_64-conda-linux-gnu-g++")
set(CMAKE_AR "${IG_COMPAT}/bin/x86_64-conda-linux-gnu-ar" CACHE FILEPATH "")
set(CMAKE_RANLIB "${IG_COMPAT}/bin/x86_64-conda-linux-gnu-ranlib" CACHE FILEPATH "")
set(CMAKE_STRIP "${IG_COMPAT}/bin/x86_64-conda-linux-gnu-strip" CACHE FILEPATH "")
# Cabeceras de X11, Wayland, PulseAudio... solo de esa carpeta: nada del sistema donde se compila (traeria una glibc nueva).
set(CMAKE_PREFIX_PATH "${IG_COMPAT}")
set(CMAKE_IGNORE_PREFIX_PATH "/usr;/usr/local")
set(CMAKE_FIND_USE_SYSTEM_ENVIRONMENT_PATH TRUE)
set(ENV{PKG_CONFIG_LIBDIR} "${IG_COMPAT}/lib/pkgconfig:${IG_COMPAT}/share/pkgconfig")
set(PKG_CONFIG_EXECUTABLE "${IG_COMPAT}/bin/pkg-config" CACHE FILEPATH "")
