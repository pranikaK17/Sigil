/** Reading a probability the right way round.
 *
 * A stored probability p is ALWAYS P(positive_class). Which class is positive
 * is a property of the task, not of the model:
 *
 *   arm A  positive = BRCA         -> p is P(disease)
 *   arm B  positive = parkinsons   -> p is P(disease)
 *   arm C  positive = NORM         -> p is P(HEALTHY)
 *
 * The sealed risk tiers (low < 0.20, high > 0.60, commitment/protocol.yaml)
 * are defined on p. So on arm C the sealed "high" tier is the high-confidence-
 * HEALTHY tier -- measured at observed_positive_rate 0.7374, i.e. 74% healthy
 * people. Printing that as "Risk tier: High" is exactly backwards, and it is
 * what this module exists to prevent.
 *
 * Two names are kept deliberately separate and both are shown:
 *
 *   sealedTier    - the protocol's own label on the P(positive) scale, so a
 *                   reader can reconcile a screen against calibration.json
 *   clinicalTier  - what it means for the patient
 *
 * Thresholds match ml/src/calibrate.py:tier_counts exactly -- low is p < low,
 * high is p > high, everything else is medium. Do not "tidy" these to >= or a
 * screen stops agreeing with the artifact it is displaying.
 */
import type { Orientation } from "./types";

export type Tiers = { low: number; high: number };
export type SealedTier = "low" | "medium" | "high";
export type ClinicalTier = "Low concern" | "Indeterminate" | "High concern";

export function sealedTier(p: number, tiers: Tiers): SealedTier {
  if (p < tiers.low) return "low";
  if (p > tiers.high) return "high";
  return "medium";
}

/** Null when the backend has not declared an orientation for this arm.
 *  A caller must render that as unknown, never as a default direction. */
export function clinicalTier(
  p: number,
  tiers: Tiers,
  orientation: Orientation | null,
): ClinicalTier | null {
  const healthy = orientation?.positive_class_is_healthy;
  if (healthy === null || healthy === undefined) return null;

  const sealed = sealedTier(p, tiers);
  if (sealed === "medium") return "Indeterminate";
  // When the positive class IS the healthy one, high P(positive) is the
  // reassuring end of the scale and the mapping inverts.
  const highIsConcerning = !healthy;
  const concerning = sealed === (highIsConcerning ? "high" : "low");
  return concerning ? "High concern" : "Low concern";
}

/** The number to put in front of a clinician: P(disease), whichever way the
 *  arm's labels happen to run. */
export function probabilityOfDisease(
  p: number,
  orientation: Orientation | null,
): number | null {
  const healthy = orientation?.positive_class_is_healthy;
  if (healthy === null || healthy === undefined) return null;
  return healthy ? 1 - p : p;
}

export function tierClasses(tier: ClinicalTier | null): string {
  if (tier === "High concern") return "text-red-700";
  if (tier === "Low concern") return "text-emerald-700";
  if (tier === "Indeterminate") return "text-amber-700";
  return "text-slate-500";
}
