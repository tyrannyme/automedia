import { note, stack } from "@strudel/web";

export default function pattern(gain) {
  return stack(
    note("<[a2,e3,c4] [f2,c3,a3] [c3,g3,e4] [g2,d3,b3]>").s("triangle").attack(0.2).release(1.2).gain(0.4),
    note("<[a4 c5 e5 c5] [a4 c5 f5 c5] [g4 c5 e5 c5] [g4 b4 d5 b4]>").s("sine").release(0.4).gain(0.25),
  ).cpm(15).gain(gain);
}
