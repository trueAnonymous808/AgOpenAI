/* What ui/drive.js makes of the drives of the rig:   node steer/sums.cjs <folder> <out.jsonl> [--clear]
   One line for each case: its name, what is wrong with it, how far it truly was off the line, and the sums. --clear: the drives are deleted afterwards. */
const fs = require('fs'), path = require('path'), { Drive } = require('../ui/drive.js');
const [folder, to] = process.argv.slice(2), clear = process.argv.includes('--clear'), out = fs.openSync(to, 'a');
const CHECKS = { 'Range of the sensor': 'Range', 'Steer angle sensor zero': 'Zero', 'Zero from day to day': 'Wander', "Jumps in the sensor's signal": 'Signal', 'Sensor against the IMU': 'Agrees', 'Motor did not follow': 'Follows', 'Turning speed': 'Speed', 'Play in the steering': 'Play', 'Antenna to the side': 'Side' };
for (const file of fs.readdirSync(folder).filter(f => f.endsWith('.csv'))) {
  const at = path.join(folder, file.slice(0, -4));
  if (!fs.existsSync(at + '.json')) continue;
  const told = JSON.parse(fs.readFileSync(at + '.json', 'utf-8')), end = told.settingsAtEnd.autoSteer, rows = fs.readFileSync(at + '.csv', 'utf-8').trim().split(/\r?\n/), head = rows.shift().split(',');
  const n = Object.fromEntries(head.map((h, i) => [h, i])), d = new Drive(), num = x => x === '' || x === undefined ? NaN : +x;
  for (const row of rows) {
    const c = row.split(',');
    d.add({ t: +c[n.t], engaged: c[n.engaged] === '1', line: c[n.line], xte: num(c[n.xte]), asked: num(c[n.asked]), actual: num(c[n.actual]), pwm: num(c[n.pwm]), roll: num(c[n.roll]),
      imu: num(c[n.imuHeading]), gps: num(c[n.gpsHeading]), speed: num(c[n.speed]), fix: num(c[n.fix]) });
  }
  const last = told.offByItself.at(-1), sums = d.sums({ gain: end.proportionalGain, minPwm: end.minPwm, maxPwm: end.maxPwm, hold: end.steerResponseHold, integral: end.integralGain, wheelbase: told.case.tractor.wheelbase,
    offset: end.learntOffset, dead: end.learntDeadTime, rate: end.learntTurnRate, centre: end.learntCentreCm, method: told.case.settings['autosteer.steerMethod'] ?? 0 }, last ? last.why : '');
  if (sums) for (const c of told.tractorCheck) { const v = CHECKS[c.name]; if (v) sums['check' + v] = [0.5, 0, 1, 1][+c.state] ?? 0.5; }
  fs.writeSync(out, JSON.stringify({ name: file.slice(0, -4), rms: told.trueXteRms, mean: told.trueXteMean, offs: told.offByItself.length, sums }) + '\n');
  if (clear) { fs.unlinkSync(at + '.csv'); fs.unlinkSync(at + '.json'); }
}
