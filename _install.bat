@echo off
setlocal enabledelayedexpansion
chcp 65001

echo Searching for Python 3.10...

for /f "tokens=*" %%i in ('where python') do (
    set "pth=%%i"
    echo !pth! | findstr "310" >nul
    if !errorlevel! equ 0 (
        set "PYTHON=!pth!"
        goto :found
    )
)

echo Python 3.10 not found in PATH.
exit /b 1

:found
echo Python 3.10 found at: %PYTHON%

%PYTHON% -m venv venv

venv/Scripts/pip install https://github.com/VOICEVOX/voicevox_core/releases/download/0.16.4/voicevox_core-0.16.4-cp310-abi3-win_amd64.whl

echo Downloading VOICEVOX core downloader...
curl -L -o download.exe https://github.com/VOICEVOX/voicevox_core/releases/download/0.16.4/download-windows-x64.exe

if %errorlevel% equ 0 (
    echo Successfully downloaded download.exe
) else (
    echo Failed to download download.exe
)

download --exclude c-api --devices cuda

venv/Scripts/pip install -r requirements.txt

IF NOT EXIST cmudict-0.7b_baseform (
    echo Downloading cmudict-0.7b_baseform...
    set PERL=perl
    perl -v >nul 2>&1
    if %errorlevel% equ 0 (
        echo install perl...
        curl -L -o strawberry-perl-5.40.0.1-64bit-portable.zip https://github.com/StrawberryPerl/Perl-Dist-Strawberry/releases/download/SP_54001_64bit_UCRT/strawberry-perl-5.40.0.1-64bit-portable.zip
        echo unzip...
        mkdir strawberry-perl
        tar -xf strawberry-perl-5.40.0.1-64bit-portable.zip -C strawberry-perl\
        del strawberry-perl-5.40.0.1-64bit-portable.zip
        @REM set PATH="%CD%\strawberry-perl\perl\bin;%PATH%"
    )
    echo download cmudict-0.7b...
    curl -L -o cmudict-0.7b http://svn.code.sf.net/p/cmusphinx/code/trunk/cmudict/cmudict-0.7b
    curl -L -o make_baseform.pl http://svn.code.sf.net/p/cmusphinx/code/trunk/cmudict/scripts/make_baseform.pl
    \strawberry-perl\perl\bin\perl.exe make_baseform.pl cmudict-0.7b cmudict-0.7b_baseform
) ELSE (
    echo cmudict-0.7b_baseform is exists.
)

pause