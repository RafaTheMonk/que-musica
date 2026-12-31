# Monta o instalador em saida\. Uso: pwsh empacotar\windows.ps1 [versão]
param([string]$Versao = '0.0.0')
$ErrorActionPreference = 'Stop'; $PSNativeCommandUseErrorActionPreference = $true
$YTDLP = '2026.12.12'
$YTDLP_SHA = '4ecf269cf8d492df9a1e5c8b52658a2b531bb18cb7739045229707fa3d8c76b6'

pip install -r requirements.txt imageio-ffmpeg==0.8.2 pyinstaller==6.22.3
python -X utf8 empacotar/licencas.py
pyinstaller --noconfirm empacotar/que-musica.spec

$ferramentas = New-Item -ItemType Directory -Force dist\QueMusica\ferramentas
Copy-Item (python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())') "$ferramentas\ffmpeg.exe"
Invoke-WebRequest "https://github.com/yt-dlp/yt-dlp/releases/download/$YTDLP/yt-dlp.exe" -OutFile "$ferramentas\yt-dlp.exe"
if ((Get-FileHash "$ferramentas\yt-dlp.exe").Hash -ne $YTDLP_SHA) { throw 'yt-dlp.exe não confere com o checksum' }

$iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (-not (Test-Path $iscc)) { choco install innosetup -y --no-progress }
& $iscc /Qp "/DVersao=$Versao" empacotar\instalador.iss
Get-ChildItem saida | Select-Object Name, Length
