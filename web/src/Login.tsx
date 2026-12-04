// The screen before the page: one passphrase, asked once, remembered by the browser.
import { Button, PasswordInput } from "@mantine/core";
import { useState } from "react";

import { api } from "./api";

export function Login({ onDone }: { onDone: () => void }) {
  const [value, setValue] = useState("");
  const [refused, setRefused] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const submit = async () => {
    setBusy(true);
    const reason = await api.login(value);
    setBusy(false);
    if (reason) setRefused(reason);
    else onDone();
  };
  return (
    <div style={{ display: "grid", placeItems: "center", height: "100%" }}>
      <form
        style={{ width: 320, display: "flex", flexDirection: "column", gap: 10 }}
        onSubmit={(e) => {
          e.preventDefault();
          void submit();
        }}
      >
        <h1 style={{ fontSize: 18, fontWeight: 600 }}>NCT, AI-first</h1>
        <div className="k-meta">Enter the passphrase to use this app.</div>
        <PasswordInput
          size="xs"
          autoFocus
          value={value}
          onChange={(e) => setValue(e.currentTarget.value)}
          error={refused}
          placeholder="Passphrase"
        />
        <Button type="submit" size="compact-sm" variant="filled" color="dark" disabled={!value || busy}>
          Continue
        </Button>
      </form>
    </div>
  );
}
