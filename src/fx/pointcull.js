// Point lights (the altar candles) are shaded only where they reach.
//
// three.js shades every PointLight on every fragment of every lit material, even beyond its
// `distance`, where the attenuation is exactly zero, and a candle of a church not shown has intensity
// 0. With fourteen candles that was about half the frame in the Renaissance crossing (WebGL, 2026-12-09:
// 4.0 ms, 2.1 with the cull; docs/architecture.md, Point lights). Here each point light's shading sits
// behind a test of its reach and its colour, so the picture is the same.
//
// PointLight.registerNode swaps the node class WebGPURenderer uses for every PointLight; main.js
// imports this module before the first frame.
import * as THREE from "three";
import { If } from "three/tsl";

class CulledPointLightNode extends THREE.PointLightNode {
  static get type() {
    return "CulledPointLightNode";
  }

  setup(builder) {
    // Touch the direct-light sums out here first: a node first used inside If() is declared (set
    // to zero) inside that block, so each candle would wipe the sums of the ones before it.
    const sums = builder.context.reflectedLight;
    if (sums) {
      sums.directDiffuse.addAssign(0);
      sums.directSpecular.addAssign(0);
    }
    const reach = this.getLightVector(builder).length();
    const lit = this.colorNode.r.add(this.colorNode.g).add(this.colorNode.b).greaterThan(0);
    If(lit.and(reach.lessThan(this.cutoffDistanceNode).or(this.cutoffDistanceNode.equal(0))), () => {
      super.setup(builder);
    });
  }
}

THREE.PointLight.registerNode(CulledPointLightNode);
