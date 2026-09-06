"use client";
import { createContext, useContext, useEffect, useState } from "react";
import { useApi } from "./useApi";

export type ArmInfo = {
  arm: string;
  label: string;
  task: string;
  n_folds: number;
  n_models: number;
};

type ArmState = {
  arm: string;
  setArm: (a: string) => void;
  arms: ArmInfo[];
  current?: ArmInfo;
  nFolds: number;
};

const Ctx = createContext<ArmState>({
  arm: "A",
  setArm: () => {},
  arms: [],
  nFolds: 5,
});

export function ArmProvider({ children }: { children: React.ReactNode }) {
  const [arm, setArm] = useState("A");
  const armsCall = useApi<{ arms: ArmInfo[]; default: string }>("/arms");
  const arms = armsCall.state === "ready" ? armsCall.data.arms : [];

  // Follow the backend's default rather than assuming A exists on disk.
  useEffect(() => {
    if (armsCall.state === "ready" && !armsCall.data.arms.some((a) => a.arm === arm)) {
      setArm(armsCall.data.default);
    }
  }, [armsCall, arm]);

  const current = arms.find((a) => a.arm === arm);

  return (
    <Ctx.Provider value={{ arm, setArm, arms, current, nFolds: current?.n_folds ?? 5 }}>
      {children}
    </Ctx.Provider>
  );
}

export const useArm = () => useContext(Ctx);
