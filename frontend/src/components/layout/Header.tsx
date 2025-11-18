import { Link, useLocation } from 'react-router-dom';
import { cn } from '@/lib/utils';

const navLinks = [
  { to: '/', label: 'Home' },
  { to: '/orthologs', label: 'Orthologs' },
  { to: '/go', label: 'GO Tool' },
  { to: '/snapshots', label: 'Snapshots' },
  { to: '/about', label: 'About' },
];

const legacyLinks = [
  { to: '/v1-tool', label: 'v1' },
  { to: '/v1-go', label: 'v1-go' },
  { to: '/v2', label: 'v2' },
];

export function Header() {
  const location = useLocation();

  return (
    <header className="border-b bg-card">
      <div className="container mx-auto flex h-16 items-center justify-between px-4">
        <Link to="/" className="flex items-center gap-2">
          <span className="text-xl font-bold tracking-tight">
            Ortholog Finder Tool
          </span>
          <span className="rounded bg-primary px-1.5 py-0.5 text-xs font-medium text-primary-foreground">
            v3.0
          </span>
        </Link>

        <nav className="flex items-center gap-6">
          {navLinks.map((link) => (
            <Link
              key={link.to}
              to={link.to}
              className={cn(
                'text-sm font-medium transition-colors hover:text-primary',
                location.pathname === link.to
                  ? 'text-primary'
                  : 'text-muted-foreground'
              )}
            >
              {link.label}
            </Link>
          ))}
          <span className="h-4 w-px bg-border" />
          {legacyLinks.map((link) => (
            <Link
              key={link.to}
              to={link.to}
              className={cn(
                'text-xs transition-colors hover:text-primary',
                location.pathname === link.to
                  ? 'text-primary'
                  : 'text-muted-foreground'
              )}
            >
              {link.label}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
