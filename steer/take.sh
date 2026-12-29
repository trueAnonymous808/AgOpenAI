#!/usr/bin/env bash
# Takes a copy of AgOpenWeb's sources for the rig: git archive of a commit into trial/work/web, then the copy's clock reads are
# turned to the program's own exchangeable clock. AgOpenWeb's folder itself is only read.
#   steer/take.sh [AgOpenWeb folder] [commit]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
from="${1:-$here/../../AgOpenWeb}"
commit="${2:-HEAD}"
web="$here/../trial/work/web"

rm -rf "$web/Shared"
mkdir -p "$web"
git -C "$from" archive "$commit" Shared Directory.Build.props global.json nuget.config nuget-local .editorconfig LICENSE.md | tar -x -C "$web"
git -C "$from" rev-parse "$commit" > "$web/COMMIT"

# Most of the program asks Clock.Current for the time, which a rig may set. Some places ask the computer: the age of the last PGN 253,
# the dead zone, the guidance's watchdog, the 150 ms wait before settings are sent. Those would run on the real clock while the
# tractor drives a hundred times faster. Only where the time comes from is changed, no figure and no rule.
cp "$here/inprogram/RunWatch.cs" "$web/Shared/AgOpenWeb.Models/RunWatch.cs"
cd "$web/Shared"
# the search for U-turns in the run's time, as AgOpenWeb's own field trials have it
sed -i 's|<InternalsVisibleTo Include="AgOpenWeb.Services.Tests" />|&<InternalsVisibleTo Include="rig" />|' AgOpenWeb.Services/AgOpenWeb.Services.csproj
grep -q 'Include="rig"' AgOpenWeb.Services/AgOpenWeb.Services.csproj
find AgOpenWeb.Models AgOpenWeb.Services AgOpenWeb.ViewModels AgOpenWeb.RemoteServer/SceneProjector.cs AgOpenWeb.RemoteWiring/RemoteServerWiring.cs -name '*.cs' \
  | grep -vE 'RunWatch.cs|/Timing/|/Threading/|/Ntrip|/Network/|/Serial/|/Configurator/|/Update/|/BugReport/|/Navigation/|/Planner/|TurnPlannerService|TaskController|UdpCommunication|FieldFileWriter|DriveRecorder' \
  | xargs sed -i -E \
    -e 's/(\bSystem\.Diagnostics\.)?\bStopwatch\.(GetTimestamp|GetElapsedTime|Frequency)\b/RunWatch.\2/g' \
    -e 's/(\bSystem\.)?\bEnvironment\.TickCount64\b/RunWatch.Ms/g' \
    -e 's/(\bSystem\.)?\bDateTime\.(UtcNow|Now)\b/RunWatch.\2/g'
sed -i -E -e 's/\bnew Timer\(/new RunTimer(/' -e 's/\breadonly Timer /readonly RunTimer /' AgOpenWeb.Services/AutoSteer/AutoSteerService.cs
# the view model's waits, and its file work beside the loop: in the run's time and in order, so that a case gives the same twice
find AgOpenWeb.ViewModels -name '*.cs' | xargs sed -i -E 's/(^|[^.[:alnum:]])Task\.(Run|Delay)\(/\1RunWatch.\2(/g'
echo "AgOpenWeb $(cat "$web/COMMIT") is in $(cd "$web" && pwd)"
