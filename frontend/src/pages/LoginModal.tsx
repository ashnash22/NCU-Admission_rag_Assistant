import React, { useState } from 'react';
import { Modal } from '../components/Modal';
import { Button } from '../components/Button';
import { ShieldCheck, LogOut } from 'lucide-react';
import { api } from '../services/api';

interface LoginModalProps {
  isOpen: boolean;
  onClose: () => void;
  onRoleChanged: (role: string) => void;
}

export const LoginModal: React.FC<LoginModalProps> = ({ isOpen, onClose, onRoleChanged }) => {
  const [apiKey, setApiKey] = useState(sessionStorage.getItem('ncu_api_key') || '');
  const [msg, setMsg] = useState('');
  const [isError, setIsError] = useState(false);

  const handleSave = async () => {
    const trimmed = apiKey.trim();
    setIsError(false);
    if (!trimmed) {
      sessionStorage.removeItem('ncu_api_key');
      onRoleChanged('APPLICANT');
      setMsg('Role set to default: APPLICANT');
      setTimeout(() => {
        setMsg('');
        onClose();
      }, 800);
      return;
    }

    try {
      const auth = await api.whoami(trimmed);
      if (!auth.authenticated) {
        sessionStorage.removeItem('ncu_api_key');
        onRoleChanged('APPLICANT');
        setIsError(true);
        setMsg('Unrecognized API key. Access remains at public APPLICANT level.');
        return;
      }
      sessionStorage.setItem('ncu_api_key', trimmed);
      onRoleChanged(auth.role);
      setMsg(`Authenticated as: ${auth.role}`);
      setTimeout(() => {
        setMsg('');
        onClose();
      }, 800);
    } catch {
      setIsError(true);
      setMsg('Unable to verify API key against backend service.');
    }
  };

  const handleClear = () => {
    sessionStorage.removeItem('ncu_api_key');
    setApiKey('');
    setIsError(false);
    onRoleChanged('APPLICANT');
    setMsg('Reverted to public APPLICANT role.');
    setTimeout(() => {
      setMsg('');
      onClose();
    }, 800);
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Institutional Authentication & RBAC">
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', fontSize: '0.875rem' }}>
        <p style={{ color: 'var(--color-text-muted)', lineHeight: 1.5 }}>
          The NCU Admission Intelligence system uses server-verified API-Key Role-Based Access Control (RBAC). Enter an authorized institutional key configured on the backend to unlock officer or administrator tools.
        </p>

        <div>
          <label style={{ display: 'block', fontWeight: 600, marginBottom: '0.35rem', color: 'var(--color-text-main)' }}>
            Institutional API Key:
          </label>
          <input
            type="password"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder="Enter institutional X-API-Key"
            style={{
              width: '100%',
              padding: '0.5rem 0.75rem',
              borderRadius: 'var(--radius-md)',
              border: '1px solid var(--color-border)',
            }}
          />
        </div>

        {msg && (
          <div style={{
            padding: '0.5rem',
            backgroundColor: isError ? '#fef2f2' : '#f0fdf4',
            color: isError ? '#dc2626' : '#16a34a',
            borderRadius: '4px',
            fontWeight: 600,
          }}>
            {msg}
          </div>
        )}

        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.5rem', marginTop: '0.5rem' }}>
          {sessionStorage.getItem('ncu_api_key') && (
            <Button variant="danger" size="sm" onClick={handleClear} leftIcon={<LogOut size={14} />}>
              Logout / Reset Role
            </Button>
          )}
          <Button variant="primary" size="sm" onClick={handleSave} leftIcon={<ShieldCheck size={14} />}>
            Apply Authentication
          </Button>
        </div>
      </div>
    </Modal>
  );
};
