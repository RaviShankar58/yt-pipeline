import React from "react";
import { MapScene } from "../../map/MapScene";
import type { MapSceneProps } from "../types";

/** A map shot: the map engine (video/src/map) as is. Its camera timing uses props.durationInFrames (default: the shot's). */
export const MapShot: React.FC<{ p: MapSceneProps; dur: number }> = ({ p, dur }) => (
  <MapScene {...p} durationInFrames={p.durationInFrames || dur} />
);
