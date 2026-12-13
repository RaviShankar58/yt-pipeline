// MapDemo: map scenes played in sequence with a short cross-fade (props from
// `python -m pipeline.tools.map_prep demo` -> video/out/map_demo_props.json).
import React from "react";
import { AbsoluteFill, interpolate, Sequence, useCurrentFrame } from "remotion";
import { MapScene, MapSceneProps } from "./MapScene";

export type MapDemoProps = { scenes: MapSceneProps[]; crossfadeFrames?: number };

export const mapDemoDefaults: MapDemoProps = {
  scenes: [
    {
      durationInFrames: 90, style: "day", layers: [{ src: "maps/base_day.jpg", bounds: [-180, -85.0511, 180, 85.0511] }],
      camera: { from: { center: [-160, 5], span: 200 }, to: { center: [-160, 0], span: 140 } },
      title: { text: "El Niño", appear: 0.5 },
    },
  ],
};

export const mapDemoDuration = (p: MapDemoProps) => {
  const x = p.crossfadeFrames ?? 8;
  return Math.max(1, p.scenes.reduce((s, sc) => s + sc.durationInFrames, 0) - x * Math.max(0, p.scenes.length - 1));
};

const Fade: React.FC<{ frames: number; children: React.ReactNode }> = ({ frames, children }) => {
  const f = useCurrentFrame();
  const o = frames > 0 ? interpolate(f, [0, frames], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 1;
  return <AbsoluteFill style={{ opacity: o }}>{children}</AbsoluteFill>;
};

export const MapDemo: React.FC<MapDemoProps> = ({ scenes, crossfadeFrames = 8 }) => {
  let from = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      {scenes.map((sc, i) => {
        const start = from;
        from += sc.durationInFrames - crossfadeFrames;
        return (
          <Sequence key={i} from={start} durationInFrames={sc.durationInFrames} layout="none">
            <Fade frames={i === 0 ? 0 : crossfadeFrames}>
              <MapScene {...sc} />
            </Fade>
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
