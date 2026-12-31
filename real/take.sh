#!/usr/bin/env bash
# Takes a copy of AgOpenWeb's sources for the trial of the orders: git archive of a commit into trial/work/real. AgOpenWeb's folder itself is only read.
#   real/take.sh [AgOpenWeb folder] [commit]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
from="${1:-$here/../../AgOpenWeb}"
commit="${2:-HEAD}"
web="$here/../trial/work/real"

rm -rf "$web/Shared"
mkdir -p "$web"
git -C "$from" archive "$commit" Shared Directory.Build.props global.json nuget.config nuget-local .editorconfig LICENSE.md | tar -x -C "$web"
git -C "$from" rev-parse "$commit" > "$web/COMMIT"

# The page is for this computer only: nobody in the network can reach it, and the computer does not ask whether they may.
sed -i 's/new TcpListener(IPAddress\.Any, /new TcpListener(IPAddress.Loopback, /' "$web/Shared/AgOpenWeb.RemoteServer/SimpleWebServer.cs"
# Beside a program that runs here in earnest, which has 5174, and beside other trials.
sed -i 's/^\( *\)Port = port;/\1Port = port = int.Parse(Environment.GetEnvironmentVariable("REAL_PORT") ?? "5291", System.Globalization.CultureInfo.InvariantCulture);/' "$web/Shared/AgOpenWeb.RemoteServer/RemoteServerHost.cs"
grep -q 'REAL_PORT' "$web/Shared/AgOpenWeb.RemoteServer/RemoteServerHost.cs"
if grep -rn "IPAddress\.Any" "$web/Shared/AgOpenWeb.RemoteServer" --include=*.cs | grep -v "^\S*\s*//"; then echo "it would listen to the network" >&2; exit 1; fi
