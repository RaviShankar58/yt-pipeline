import React from "react";
import type { Shot } from "./types";
import { CharacterScene } from "./scenes/CharacterScene";
import { CounterScene } from "./scenes/CounterScene";
import { HeadlinesScene } from "./scenes/HeadlinesScene";
import { IconsScene } from "./scenes/IconsScene";
import { PhotoScene } from "./scenes/PhotoScene";
import { TimelineScene } from "./scenes/TimelineScene";
import { TitleScene } from "./scenes/TitleScene";
import { VersusScene } from "./scenes/VersusScene";
import { MapShot } from "./scenes/MapShot";

/** Shot type → scene component. `dur` = frames the shot is on screen (including the overlap under the next shot). */
export const ShotView: React.FC<{ shot: Shot; dur: number }> = ({ shot, dur }) => {
  switch (shot.type) {
    case "map": return <MapShot p={shot.props} dur={dur} />;
    case "character": return <CharacterScene p={shot.props} dur={dur} />;
    case "counter": return <CounterScene p={shot.props} dur={dur} />;
    case "versus": return <VersusScene p={shot.props} dur={dur} />;
    case "headlines": return <HeadlinesScene p={shot.props} dur={dur} />;
    case "timeline": return <TimelineScene p={shot.props} dur={dur} />;
    case "title": return <TitleScene p={shot.props} dur={dur} />;
    case "photo": return <PhotoScene p={shot.props} dur={dur} />;
    case "icons": return <IconsScene p={shot.props} dur={dur} />;
    default: return null;
  }
};

export const SHOT_TYPES = ["map", "character", "counter", "versus", "headlines", "timeline", "title", "photo", "icons"] as const;
