// Starts the page: the Lyric theme, the three style sheets, and the app.
import "@mantine/core/styles.css";
import "./lyric-base.css";
import "./styles.css";

import { MantineProvider } from "@mantine/core";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./App";
import { LYRIC_THEME } from "./base/theme";

createRoot(document.getElementById("root") as HTMLElement).render(
  <StrictMode>
    <MantineProvider theme={LYRIC_THEME} forceColorScheme="light">
      <App />
    </MantineProvider>
  </StrictMode>,
);
