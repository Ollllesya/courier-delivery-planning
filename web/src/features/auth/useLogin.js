import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { useLocation, useNavigate } from 'react-router-dom';
import { api } from '@/services/api';
import { saveSession } from './session';

const DEFAULT_REDIRECT = '/parcels';

export function useLogin() {
  const navigate = useNavigate();
  const location = useLocation();
  const [login, setLogin] = useState('');
  const [password, setPassword] = useState('');
  const [isPasswordVisible, setIsPasswordVisible] = useState(false);

  const mutation = useMutation({
    mutationFn: api.login,
    onSuccess: (session) => {
      saveSession(session);
      const from = location.state?.from;
      navigate(from ? `${from.pathname}${from.search}` : DEFAULT_REDIRECT, { replace: true });
    },
  });

  const isSubmitDisabled = login.trim() === '' || password === '' || mutation.isPending;

  const handleSubmit = (event) => {
    event.preventDefault();
    if (isSubmitDisabled) return;
    mutation.mutate({ login: login.trim(), password });
  };

  return {
    login,
    password,
    isPasswordVisible,
    isSubmitDisabled,
    isLoading: mutation.isPending,
    errorMessage: mutation.error?.message ?? null,
    onLoginChange: setLogin,
    onPasswordChange: setPassword,
    onTogglePassword: () => setIsPasswordVisible((value) => !value),
    onSubmit: handleSubmit,
  };
}
