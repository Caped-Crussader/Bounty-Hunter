import { describe, expect, it } from "vitest";
import { classify, groupFitsByStar, parseTceCsv } from "./tce";

describe("parseTceCsv", () => {
  it("converts catalogue durations from hours to days", () => {
    const { tces } = parseTceCsv("kepid,tce_period,tce_time0bk,tce_duration\n3529290,13.7281,143.553,6\n");
    expect(tces).toEqual([{ kepid: "3529290", period: 13.7281, t0: 143.553, duration: 0.25 }]);
  });

  it("keeps a plain duration column in days", () => {
    const { tces } = parseTceCsv("kepler_id,period,t0,duration\n1,10,5,0.25");
    expect(tces[0].duration).toBe(0.25);
  });

  it("reads NASA Exoplanet Archive exports", () => {
    const text =
      '\ufeff# comment, with a comma\r\nrowid,KEPID,note,tce_period,tce_time0bk,tce_duration\r\n1,003529290,"a, b",10,5,6\r\n';
    expect(parseTceCsv(text)).toEqual({
      tces: [{ kepid: "3529290", period: 10, t0: 5, duration: 0.25 }],
      skipped: 0,
    });
  });

  it("skips rows it cannot use and counts them", () => {
    const text = "kepid,period,t0,duration\n1,10,5,0.2\n2,,5,0.2\n3,10,x,0.2\n4,0,5,0.2\n5,1,5,2\n,10,5,0.2";
    const { tces, skipped } = parseTceCsv(text);
    expect(tces.map((tce) => tce.kepid)).toEqual(["1"]);
    expect(skipped).toBe(5);
  });

  it("names the missing columns", () => {
    expect(() => parseTceCsv("kepid,tce_period\n1,2")).toThrow("tce_time0bk, tce_duration");
    expect(() => parseTceCsv("")).toThrow("empty");
  });
});

describe("groupFitsByStar", () => {
  it("groups long-cadence files by Kepler ID without leading zeros", () => {
    const names = [
      "kplr003529290-2009166043257_llc.fits",
      "kplr003529290-2009259160929_llc.fits",
      "kplr011442793-2013131215648_llc.fits",
      "kplr003529290-2009166043257_slc.fits",
      "notes.txt",
    ];
    const stars = groupFitsByStar(names.map((name) => new File([], name)));
    expect([...stars].map(([kepid, files]) => [kepid, files.length])).toEqual([
      ["3529290", 2],
      ["11442793", 1],
    ]);
  });
});

describe("classify", () => {
  it.each([
    [0.29, "FALSE POSITIVE"],
    [0.3, "CANDIDATE"],
    [0.7, "CANDIDATE"],
    [0.71, "CONFIRMED"],
  ])("labels a score of %d as %s", (score, label) => {
    expect(classify(score, { low: 0.3, high: 0.7 })).toBe(label);
  });
});
