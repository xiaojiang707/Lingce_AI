import { createContext, useContext, useEffect, useMemo, useState } from "react";

const ThemeContext = createContext(null);

function resolveTheme(theme) {
  if (theme === "system") {
    return window.matchMedia?.("(prefers-color-scheme: light)").matches ? "light" : "dark";
  }
  return theme;
}

export function ThemeProvider({ children }) {
  const [theme, setTheme] = useState(localStorage.getItem("ai-testflow-theme") || "dark");
  const activeTheme = resolveTheme(theme);

  useEffect(() => {
    document.documentElement.classList.toggle("light", activeTheme === "light");
    document.documentElement.classList.toggle("dark", activeTheme === "dark");
    localStorage.setItem("ai-testflow-theme", theme);
  }, [theme, activeTheme]);

  const value = useMemo(() => ({ theme, activeTheme, setTheme }), [theme, activeTheme]);
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  return useContext(ThemeContext);
}
