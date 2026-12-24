// Glare around what is far brighter than the eye is adapted to (?debug&bloom=off: without): windows,
// stained panes and flames seen from a dim interior. The scene is drawn into a half-float target
// (with the renderer's MSAA); what is above TUNING.bloom.threshold after exposure, capped at `cap`
// so one window cannot flood the picture, is blurred (three.js BloomNode, five levels at half size)
// and added back before tone mapping. Out of doors the exposure is low, so sunlit stone stays under
// the threshold and nothing glows but the sun.
import * as THREE from "three";
import { float, luminance, max, min, pass, toneMappingExposure, vec4 } from "three/tsl";
import { bloom } from "three/addons/tsl/display/BloomNode.js";
import { TUNING } from "../tuning.js";

export function createBloom(renderer, scene, camera, over = {}) {
  const B = { ...TUNING.bloom, ...over };
  const colour = pass(scene, camera).getTextureNode("output");
  const seen = colour.rgb.mul(toneMappingExposure);
  const capped = seen.mul(min(float(1), float(B.cap).div(max(luminance(seen), 1e-6))));
  const glow = bloom(vec4(capped, 1), B.strength, B.radius, B.threshold);
  glow.smoothWidth.value = B.knee;
  const pipeline = new THREE.RenderPipeline(renderer);
  pipeline.outputNode = vec4(colour.rgb.add(glow.rgb.div(toneMappingExposure)), colour.a);
  return { render: () => pipeline.render() };
}
