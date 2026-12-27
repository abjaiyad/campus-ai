import type { ReactNode } from "react";

interface AppShellProps {
  sidebar: ReactNode;
  header: ReactNode;
  content: ReactNode;
  composer: ReactNode;
}

export function AppShell({
  sidebar,
  header,
  content,
  composer,
}: AppShellProps) {
  return (
    <div className="app-shell">
      {sidebar}
      <div className="application-main">
        {header}
        <main className="content-scroll" aria-label="Campus AI content">
          {content}
        </main>
        {composer}
      </div>
    </div>
  );
}
