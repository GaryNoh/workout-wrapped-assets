import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

// All fonts are SIL Open Font License (see engine/FONTS.md).
Promise.all([
  loadFont({ family: "Pretendard", url: staticFile("fonts/Pretendard-Medium.otf"), weight: "500" }),
  loadFont({ family: "Pretendard", url: staticFile("fonts/Pretendard-Bold.otf"), weight: "700" }),
  loadFont({ family: "Pretendard", url: staticFile("fonts/Pretendard-ExtraBold.otf"), weight: "800" }),
  loadFont({ family: "InterTight", url: staticFile("fonts/inter-tight-latin-900-normal.woff2"), weight: "900" }),
  loadFont({ family: "BarlowC", url: staticFile("fonts/barlow-condensed-latin-900-italic.woff2"), weight: "900", style: "italic" }),
]);
