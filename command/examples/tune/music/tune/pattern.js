import { note, stack } from "@strudel/web";

// Four bars, two seconds each. The pegs on the plate follow the first line.
export default function pattern(gain) {
  return stack(
    note("<[e4 ~ g4 a4 ~ c5 ~ a4] [g4 ~ e4 ~ d4 ~ e4 ~] [c4 ~ e4 g4 ~ a4 ~ g4] [d4 ~ e4 d4 c4 ~ ~ ~]>").s("triangle").attack(0.004).decay(0.5).sustain(0).release(0.3).gain(0.5),
    note("<[e4 ~ g4 a4 ~ c5 ~ a4] [g4 ~ e4 ~ d4 ~ e4 ~] [c4 ~ e4 g4 ~ a4 ~ g4] [d4 ~ e4 d4 c4 ~ ~ ~]>").add(note(12)).s("sine").attack(0.002).decay(0.22).sustain(0).gain(0.22),
    note("<[c3,g3] [a2,e3] [f2,c3] [g2,d3]>").s("triangle").attack(0.05).release(0.8).gain(0.26),
    note("<c2 a1 f1 g1>").struct("x ~ x x").s("sine").decay(0.4).sustain(0.1).gain(0.5),
    note("c1").struct("x*4").s("sine").decay(0.12).sustain(0).gain(0.55),
    note("c7").struct("~ x ~ x ~ x ~ x").s("square").decay(0.02).sustain(0).lpf(9000).gain(0.05),
  )
    .cpm(30)
    .gain(gain);
}
