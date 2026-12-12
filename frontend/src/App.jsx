import { HashRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Accueil from './pages/Accueil';
import Factures from './pages/Factures';
import Rapports from './pages/Rapports';
import SyncPage from './pages/SyncPage';

export default function App() {
  // Choix : HashRouter — SPA statique écrite pour servir sur une IUT/serveur
  // minimaliste sans configuration de fallback serveur (cf. docs/BENCHMARKS.md).
  return (
    <HashRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<Accueil />} />
          <Route path="/factures" element={<Factures />} />
          <Route path="/rapports" element={<Rapports />} />
          <Route path="/sync" element={<SyncPage />} />
          <Route path="*" element={<Accueil />} />
        </Routes>
      </Layout>
    </HashRouter>
  );
}
