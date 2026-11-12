import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./auth";
import Layout from "./components/Layout";
import { Empty, Loading } from "./components/States";
import Dashboard from "./pages/Dashboard";
import Escalations from "./pages/Escalations";
import Login from "./pages/Login";
import NewTask from "./pages/NewTask";
import NotFound from "./pages/NotFound";
import TaskDetail from "./pages/TaskDetail";
import Tasks from "./pages/Tasks";
import { CAN_ASSIGN } from "./utils";

function Protected() {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Loading label="Opening your account" />;
  if (!user) return <Navigate to="/login" state={{ from: location.pathname + location.search }} replace />;
  return <Layout />;
}

function OnlyFor({ roles, children }) {
  const { user } = useAuth();
  if (!roles.includes(user.role)) {
    return <Empty title="You cannot assign tasks">Only the Director, Principal and Heads of Department can create tasks.</Empty>;
  }
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Protected />}>
        <Route index element={<Dashboard />} />
        <Route path="tasks" element={<Tasks />} />
        <Route path="tasks/new" element={<OnlyFor roles={CAN_ASSIGN}><NewTask /></OnlyFor>} />
        <Route path="tasks/:id" element={<TaskDetail />} />
        <Route path="escalations" element={<Escalations />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
