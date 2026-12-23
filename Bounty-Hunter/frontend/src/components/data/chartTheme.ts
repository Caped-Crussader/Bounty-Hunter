/** Shared look of the charts: quiet axes and a tooltip that matches the cards. */
export const AXIS_PROPS = {
  stroke: "hsl(var(--border))",
  tick: { fill: "hsl(var(--muted-foreground))", fontSize: 12 },
  tickLine: false,
};

export const TOOLTIP_PROPS = {
  isAnimationActive: false,
  separator: ": ",
  contentStyle: {
    backgroundColor: "hsl(var(--popover))",
    border: "1px solid hsl(var(--border))",
    borderRadius: "6px",
  },
  labelStyle: { color: "hsl(var(--muted-foreground))" },
  itemStyle: { color: "hsl(var(--popover-foreground))" },
};
