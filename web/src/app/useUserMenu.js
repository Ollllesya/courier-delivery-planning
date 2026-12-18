import { useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { api } from '@/services/api';
import { clearToken, getUser } from '@/features/auth/session';
import { getInitials } from '@/shared/format/name';
import { uk } from '@/shared/i18n/uk';
import { useToast } from '@/shared/ui/toastContext';

export function useUserMenu() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const toast = useToast();
  const user = getUser();

  const logout = () => {
    api.logout().catch(() => {});
    clearToken();
    queryClient.clear();
    navigate('/login', { replace: true });
  };

  const resetDemo = async () => {
    try {
      await api.resetDemo();
      queryClient.clear();
      toast.success(uk.userMenu.resetDemoDone);
    } catch (error) {
      toast.error(error.message);
    }
  };

  return {
    initials: user ? getInitials(user.fullName) : '',
    name: uk.role.dispatcher,
    fullName: user?.fullName ?? '',
    canResetDemo: api.capabilities.canResetDemo,
    onLogout: logout,
    onResetDemo: resetDemo,
  };
}
