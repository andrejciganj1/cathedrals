// Hour of day -> sun angles and direction (three.js axes: x east, y up, z south; north is -z).
// Pure: no three.js, no DOM.
import { TUNING } from "../tuning.js";

const RAD = Math.PI / 180;

// Azimuth in degrees clockwise from north: east at 6, south at 12, west at 18.
export function sunAngles(hour, maxElevationDeg = TUNING.sun.maxElevationDeg) {
  return {
    azimuthDeg: 90 + 15 * (hour - 6),
    elevationDeg: maxElevationDeg * Math.sin((Math.PI * (hour - 6)) / 12),
  };
}

// Unit vector toward a sun at this azimuth (clockwise from north) and elevation.
export function directionFromAngles(azimuthDeg, elevationDeg) {
  const az = azimuthDeg * RAD;
  const el = elevationDeg * RAD;
  return [Math.cos(el) * Math.sin(az), Math.sin(el), -Math.cos(el) * Math.cos(az)];
}

// Unit vector toward the sun.
export function sunDirection(hour, maxElevationDeg = TUNING.sun.maxElevationDeg) {
  const { azimuthDeg, elevationDeg } = sunAngles(hour, maxElevationDeg);
  return directionFromAngles(azimuthDeg, elevationDeg);
}

export function clampHour(h, minHour = TUNING.sun.minHour, maxHour = TUNING.sun.maxHour) {
  if (!Number.isFinite(h)) return minHour;
  return Math.min(maxHour, Math.max(minHour, h));
}

// Air mass for a sun at this elevation (Kasten and Young 1989); finite at the horizon.
function airMass(elevationDeg) {
  const z = 90 - Math.max(0, elevationDeg);
  return 1 / (Math.cos(z * RAD) + 0.50572 * Math.pow(96.07995 - z, -1.6364));
}

// Direct sunlight relative to the bake sun's elevation, from the Meinel clear-sky model
// (direct irradiance proportional to 0.7^(AM^0.678)). Exactly 1 at the bake elevation, so the
// live sun and the baked indirect light keep their balance there; it fades near the horizon.
export function sunStrength(elevationDeg, bakeElevationDeg = TUNING.sun.bakeElevationDeg) {
  const dni = (el) => Math.pow(0.7, Math.pow(airMass(el), 0.678));
  return dni(elevationDeg) / dni(bakeElevationDeg);
}
