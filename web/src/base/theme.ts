// The Mantine theme of the Lyric design system, as in the design.
import { createTheme } from "@mantine/core";

export const LYRIC_THEME = createTheme({
  primaryColor: "blue",
  primaryShade: { light: 5, dark: 4 },
  fontFamily: "'Inter', sans-serif",
  fontFamilyMonospace: "'JetBrains Mono', 'Consolas', monospace",
  fontSizes: { xxs: "10px", xs: "12px", sm: "13px", md: "14px", lg: "18px", xl: "24px", xxl: "32px" },
  spacing: {
    none: "0",
    xxxxxs: "2px",
    xxxxs: "4px",
    xxxs: "6px",
    xxs: "8px",
    xs: "10px",
    sm: "12px",
    md: "16px",
    lg: "20px",
    xl: "24px",
    xxl: "32px",
    xxxl: "40px",
    xxxxl: "48px",
    xxxxxl: "56px",
    xxxxxxl: "64px",
  },
  radius: {
    zero: "0",
    xxs: "1px",
    xs: "2px",
    sm: "4px",
    md: "6px",
    lg: "8px",
    xl: "12px",
    xxl: "16px",
    full: "9999px",
  },
  defaultRadius: "xs",
});
