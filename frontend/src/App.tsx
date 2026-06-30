import { Navigate, Route, Routes } from 'react-router-dom'

import { ProtectedRoute } from './auth/ProtectedRoute'
import { RoleRoute } from './auth/RoleRoute'
import { AppLayout } from './components/layout/AppLayout'
import { AdminDocumentsPage } from './pages/AdminDocumentsPage'
import { AdminLogsPage } from './pages/AdminLogsPage'
import { ChatPage } from './pages/ChatPage'
import { DocumentsPage } from './pages/DocumentsPage'
import { LoginPage } from './pages/LoginPage'
import { NotFoundPage } from './pages/NotFoundPage'

function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/chat" replace />} />
        <Route path="chat" element={<ChatPage />} />
        <Route path="documents" element={<DocumentsPage />} />

        <Route
          path="admin/documents"
          element={
            <RoleRoute allowedRoles={['admin']}>
              <AdminDocumentsPage />
            </RoleRoute>
          }
        />

        <Route
          path="admin/logs"
          element={
            <RoleRoute allowedRoles={['admin']}>
              <AdminLogsPage />
            </RoleRoute>
          }
        />
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}

export default App