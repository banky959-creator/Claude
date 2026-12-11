import React from "react";
import { Composition } from "remotion";
import { Essentials, TOTAL } from "./Essentials";

export const Root: React.FC = () => (
  <Composition id="Essentials" component={Essentials} durationInFrames={TOTAL} fps={30} width={1080} height={1920} />
);
