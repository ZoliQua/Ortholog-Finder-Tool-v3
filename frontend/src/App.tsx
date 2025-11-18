import { Routes, Route } from 'react-router-dom';
import { Layout } from '@/components/layout/Layout';
import { LandingPage } from '@/pages/LandingPage';
import { QueryPage } from '@/pages/QueryPage';
import { GoQueryPage } from '@/pages/GoQueryPage';
import { AboutPage } from '@/pages/AboutPage';
import { SnapshotsPage } from '@/pages/SnapshotsPage';
import { LegacyV1Page } from '@/pages/LegacyV1Page';
import { LegacyV1GoPage } from '@/pages/LegacyV1GoPage';
import { LegacyV2Page } from '@/pages/LegacyV2Page';

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<LandingPage />} />
        <Route path="orthologs" element={<QueryPage />} />
        <Route path="go" element={<GoQueryPage />} />
        <Route path="snapshots" element={<SnapshotsPage />} />
        <Route path="about" element={<AboutPage />} />
        <Route path="v1-tool" element={<LegacyV1Page />} />
        <Route path="v1-go" element={<LegacyV1GoPage />} />
        <Route path="v2" element={<LegacyV2Page />} />
      </Route>
    </Routes>
  );
}
