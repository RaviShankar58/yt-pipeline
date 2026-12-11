import React from "react";
import { Composition, Still } from "remotion";
import { BrandTest } from "./compositions/BrandTest";
import { BrandLogoSquare, LogoMark, Wordmark } from "./compositions/Logo";
import { LogoR } from "./compositions/LogoR";
import { EndCard, endCardDefaults } from "./compositions/EndCard";
import { Short, shortDefaults, ShortProps } from "./compositions/Short";
import { ShortDuo, shortDuoDefaults, ShortDuoProps } from "./compositions/ShortDuo";

export const RemotionRoot: React.FC = () => (
  <>
    <Still id="BrandTest" component={BrandTest} width={1280} height={720} />
    <Still id="Logo" component={LogoMark} width={800} height={800} defaultProps={{ round: true }} />
    <Still id="LogoSquare" component={LogoMark} width={800} height={800} defaultProps={{ round: false }} />
    <Still id="Wordmark" component={Wordmark} width={1600} height={420} />
    <Still id="BrandLogoSquare" component={BrandLogoSquare} width={800} height={800} />
    <Still id="LogoR-rupee" component={LogoR} width={800} height={800} defaultProps={{ variant: "rupee" as const }} />
    <Still id="LogoR-bubble" component={LogoR} width={800} height={800} defaultProps={{ variant: "bubble" as const }} />
    <Still id="LogoR-bars" component={LogoR} width={800} height={800} defaultProps={{ variant: "bars" as const }} />
    <Still id="LogoR-spark" component={LogoR} width={800} height={800} defaultProps={{ variant: "spark" as const }} />

    <Composition id="EndCard" component={EndCard} width={1080} height={1920} fps={30} durationInFrames={90} defaultProps={endCardDefaults} />
    <Composition
      id="Short"
      component={Short}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={150}
      defaultProps={shortDefaults}
      calculateMetadata={({ props }: { props: ShortProps }) => ({ durationInFrames: props.durationInFrames, fps: props.fps })}
    />
    <Composition
      id="ShortDuo"
      component={ShortDuo}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={120}
      defaultProps={shortDuoDefaults}
      calculateMetadata={({ props }: { props: ShortDuoProps }) => ({ durationInFrames: props.durationInFrames, fps: props.fps })}
    />
  </>
);
