import { lazy, Suspense } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import Index from "./pages/Index";
import NotFound from "./pages/NotFound";

// Loaded on demand: the chart library is most of the download.
const Data = lazy(() => import("./pages/Data"));

const App = () => (
  <BrowserRouter>
    <Suspense>
      <Routes>
        <Route path="/" element={<Index />} />
        <Route path="/data" element={<Data />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Suspense>
  </BrowserRouter>
);

export default App;
