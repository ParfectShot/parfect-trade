/// <reference types="vite/client" />
import type { ReactNode } from 'react'
import {
  Outlet,
  createRootRouteWithContext,
  HeadContent,
  Scripts,
  Link,
} from '@tanstack/react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import appCss from '~/styles/app.css?url'

interface RouterContext {
  queryClient: QueryClient
}

export const Route = createRootRouteWithContext<RouterContext>()({
  head: () => ({
    meta: [
      { charSet: 'utf-8' },
      { name: 'viewport', content: 'width=device-width, initial-scale=1' },
      { title: 'parfect-trade' },
    ],
    links: [
      { rel: 'stylesheet', href: appCss },
      {
        rel: 'stylesheet',
        href: 'https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&display=swap',
      },
    ],
  }),
  component: RootComponent,
  shellComponent: RootDocument,
})

function RootComponent() {
  const { queryClient } = Route.useRouteContext()
  return (
    <QueryClientProvider client={queryClient}>
      <div className="min-h-screen bg-bg">
        <nav className="border-b border-border px-6 py-3 flex items-center gap-6">
          <span className="font-mono text-sm font-bold tracking-tight text-accent">
            parfect-trade
          </span>
          <div className="flex gap-4 text-sm">
            <Link
              to="/backtest"
              className="text-text-muted hover:text-text transition-colors"
              activeProps={{ className: 'text-text font-medium' }}
            >
              Backtest
            </Link>
            <Link
              to="/compare"
              className="text-text-muted hover:text-text transition-colors"
              activeProps={{ className: 'text-text font-medium' }}
            >
              Compare
            </Link>
          </div>
        </nav>
        <main className="px-6 py-4">
          <Outlet />
        </main>
      </div>
    </QueryClientProvider>
  )
}

function RootDocument({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en" className="dark">
      <head>
        <HeadContent />
      </head>
      <body className="bg-bg text-text">
        {children}
        <Scripts />
      </body>
    </html>
  )
}
