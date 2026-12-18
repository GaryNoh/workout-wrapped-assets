import { Composition } from "remotion";
import { frames, OneScene, Recap, totalFrames } from "./Recap";
import type { WrappedData } from "./schema";
import sample from "./data/sample.json";
import "./fonts";

const SAMPLE = sample as WrappedData;

// Render with your own data: npx remotion render src/index.ts Recap out.mp4 --props=path/to/wrapped.json
// (the JSON must be {"data": WrappedData})
export const Root = () => (
  <>
    <Composition id="Recap" component={Recap} fps={30} width={1080} height={1920}
      defaultProps={{ data: SAMPLE }} durationInFrames={totalFrames(SAMPLE)}
      calculateMetadata={({ props }) => ({ durationInFrames: totalFrames(props.data) })} />
    <Composition id="Scene" component={OneScene} fps={30} width={1080} height={1920}
      defaultProps={{ data: SAMPLE, index: 1 }} durationInFrames={150}
      calculateMetadata={({ props }) => ({ durationInFrames: frames(props.data.scenes[props.index].dur) })} />
  </>
);
