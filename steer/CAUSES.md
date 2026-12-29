# What can be wrong when it steers badly

The causes that Agronika tells apart from what the page shows while AutoSteer drives. The farmer is told the likeliest one, and what to do about it. One case of the exam has one cause.

| Cause | What is wrong | In the rig | What helps |
|---|---|---|---|
| `fine` | Nothing: it holds the line as well as this ground and receiver allow | defaults, any sound tractor | nothing to set |
| `gain-low` | The wheels come late and stay short of what is asked, though the motor could: it is given too little | `autosteer.proportionalGain` far too small for this motor | bigger Proportional Gain |
| `gain-high` | The wheels swing round the angle asked for: the motor is given too much | a quick motor (`motor.degSPerPwm`) with the gain and power of a slow one | smaller Proportional Gain |
| `min-pwm-low` | Small corrections do not move the wheels, the motor hums and stands until the error has grown | `motor.friction` well above `autosteer.minPwm` | bigger Minimum PWM |
| `motor-weak` | The motor or the hydraulics are slow, though they get much power | small `motor.degSPerPwm`, `motor.maxDegS` | not a setting: oil, pump, filter, motor |
| `motor-dead` | The motor gets power, the wheels stand | `motor.deadFrom` | not a setting: fuse, plug, clutch |
| `look-short` | The wheels do what is asked, but the tractor weaves across the line | `autosteer.steerResponseHold` too small for speed and delay | bigger look-ahead |
| `look-long` | The wheels do what is asked, but it comes back to the line slowly, in long bends | `autosteer.steerResponseHold` far too big | smaller look-ahead |
| `play` | Play in the joints that the sensor does not see: it weaves although the sensor shows the right angle | `motor.playDeg` with `sensor.atMotor` | not a setting: joints, sensor's mounting |
| `sensor-zero` | The steering sensor's zero is wrong: straight ahead it shows an angle | `sensor.zeroDeg` | Zero WAS |
| `sensor-scale` | The sensor's degrees are too big or too small | `sensor.scale`, `autosteer.countsPerDegree` | counts per degree |
| `sensor-jumps` | The sensor's signal jumps or trembles: a bad contact | `sensor.jumpsPerMin`, `sensor.jumpDeg`, `sensor.noiseDeg` | not a setting: plug, cable |
| `sensor-stuck` | The sensor's reading stands still | `sensor.stuckFrom` | not a setting: linkage, plug |
| `roll-zero` | The roll's zero is wrong: the page says "on the line", the tractor drives beside it, to the same side of the driver both ways | `imu.rollZeroDeg` | Zero Roll |
| `roll-inverted` | The roll is counted the wrong way round: on a slope it drives beside the line | `imu.rollInverted` on a slope | Invert roll |
| `gps-jumps` | The position jumps to the side now and then | `gps.jumpsPerMin`, `gps.jumpM` | not a setting: antenna, trees, correction |
| `no-rtk` | No RTK fix: the position wanders | `gps.fix` 5 or 1 | the correction |
| `heading-bad` | The heading from the IMU trembles or runs away | `imu.driftDegMin`, `imu.noiseDeg` | not a setting: where the module sits |
| `rough` | The ground throws the tractor about; the steering answers well | `ground.rough` | drive slower |
| `reversed` | The motor or the sensor is connected the wrong way round: AutoSteer goes off at once | `motor.inverted`, `sensor.inverted` | Invert Motor, Invert WAS |

`look-short` and `look-long` exist only under pure pursuit (`steerMethod` 0): the other methods do not go by the look-ahead, so there the helper never names them and never proposes another one.

`sensor-zero` begins at two degrees: the program learns the zero while it drives, and a sensor that is one degree out does nothing that anybody could measure on the line.

`roll-inverted` can hardly be seen on the line. The tractor drives beside it by twice the antenna's height times the sine of the slope (0.7 m at 8 degrees), the same in both directions, and the page shows the line held.
So the helper seldom names it, and rather says that it finds nothing wrong. What would show it is the compass right behind a U-turn on a slope: a tractor slides downhill a little, so its heading stands uphill of its course,
and with an inverted roll it seems to be the other side. Only the program itself has both undisturbed.

What the program shows about the state (no position, module silent, no line, not the operator, a message why it went off) is worked out by `service/aoa/rules.py`, not from measurements.
