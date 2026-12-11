import React from "react";
import { Composition } from "remotion";
import { CopperHour, TOTAL } from "./CopperHour";

export const Root: React.FC = () => (
  <Composition
    id="CopperHour"
    component={CopperHour}
    durationInFrames={TOTAL}
    fps={30}
    width={1080}
    height={1920}
  />
);
