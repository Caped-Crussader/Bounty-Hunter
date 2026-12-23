import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, classifyLightCurve, type LightCurveResult } from "@/lib/api";
import type { Tce } from "@/lib/tce";

export interface Job {
  tce: Tce;
  files: File[];
}

export interface AnalysisResult extends LightCurveResult {
  id: number;
  tce: Tce;
}

const isAbort = (error: unknown) => error instanceof DOMException && error.name === "AbortError";

// Only a rejected light curve (400) is specific to one star. Anything else would fail for every star.
const isSpecificToOneStar = (error: unknown) => error instanceof ApiError && error.status === 400;

const describe = (error: unknown) =>
  error instanceof ApiError ? error.message : "Could not reach the API. Check that the backend is running.";

/** Sends TCEs to the API one at a time and collects the results. */
export function useAnalysis() {
  const [results, setResults] = useState<AnalysisResult[]>([]);
  const [log, setLog] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState({ done: 0, total: 0 });
  const [isRunning, setIsRunning] = useState(false);
  const controller = useRef<AbortController | null>(null);

  useEffect(() => () => controller.current?.abort(), []);

  const run = useCallback(async (jobs: Job[]) => {
    const abort = new AbortController();
    controller.current = abort;
    const write = (message: string) => setLog((lines) => [...lines, `[${new Date().toLocaleTimeString()}] ${message}`]);

    setResults([]);
    setLog([]);
    setError(null);
    setProgress({ done: 0, total: jobs.length });
    setIsRunning(true);
    write(`Analysing ${jobs.length} TCE${jobs.length === 1 ? "" : "s"}`);

    let failed = 0;
    try {
      for (const [id, { tce, files }] of jobs.entries()) {
        try {
          const result = await classifyLightCurve(tce, files, abort.signal);
          setResults((previous) => [...previous, { id, tce, ...result }]);
          write(`KIC ${tce.kepid}: score ${result.score.toFixed(3)} from ${files.length} files`);
        } catch (e) {
          if (!isSpecificToOneStar(e)) throw e;
          failed += 1;
          write(`KIC ${tce.kepid}: failed. ${describe(e)}`);
        }
        setProgress({ done: id + 1, total: jobs.length });
      }
      write(failed ? `Finished. ${failed} could not be analysed.` : "Finished");
    } catch (e) {
      if (isAbort(e)) {
        write("Cancelled");
      } else {
        setError(describe(e));
        write(`Stopped. ${describe(e)}`);
      }
    } finally {
      setIsRunning(false);
    }
  }, []);

  const cancel = useCallback(() => controller.current?.abort(), []);

  return { results, log, error, progress, isRunning, run, cancel };
}
