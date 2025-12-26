import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { toast } from 'sonner';
import axios from 'axios';
import { ArrowLeft } from 'lucide-react';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function ForgotPassword() {
  const [step, setStep] = useState(1); // 1: Enter email, 2: Enter code, 3: Reset password
  const [email, setEmail] = useState('');
  const [code, setCode] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleRequestCode = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      await axios.post(`${API}/auth/forgot-password`, { email });
      toast.success('Código de verificação enviado para seu email!');
      setStep(2);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Erro ao enviar código');
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyCode = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      await axios.post(`${API}/auth/verify-code`, { email, code });
      toast.success('Código verificado! Agora defina sua nova senha.');
      setStep(3);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Código inválido ou expirado');
    } finally {
      setLoading(false);
    }
  };

  const handleResetPassword = async (e) => {
    e.preventDefault();
    
    if (newPassword !== confirmPassword) {
      toast.error('As senhas não coincidem');
      return;
    }

    if (newPassword.length < 6) {
      toast.error('A senha deve ter pelo menos 6 caracteres');
      return;
    }

    setLoading(true);

    try {
      await axios.post(`${API}/auth/reset-password`, {
        email,
        code,
        new_password: newPassword
      });
      toast.success('Senha redefinida com sucesso! Faça login com sua nova senha.');
      navigate('/login');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Erro ao redefinir senha');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center py-12 px-6" data-testid="forgot-password-page">
      <Card className="w-full max-w-md">
        <CardHeader className="space-y-2">
          <CardTitle className="text-3xl font-heading font-bold tracking-tight" data-testid="forgot-password-title">
            {step === 1 && 'Recuperar Senha'}
            {step === 2 && 'Código de Verificação'}
            {step === 3 && 'Nova Senha'}
          </CardTitle>
          <CardDescription data-testid="forgot-password-description">
            {step === 1 && 'Digite seu email para receber o código'}
            {step === 2 && 'Digite o código de 6 dígitos enviado para seu email'}
            {step === 3 && 'Digite sua nova senha'}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {step === 1 && (
            <form onSubmit={handleRequestCode} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  placeholder="seu@email.com"
                  data-testid="email-input"
                />
              </div>
              <Button
                type="submit"
                className="w-full bg-[hsl(var(--brand-accent))] hover:bg-[hsl(var(--brand-accent-hover))]"
                disabled={loading}
                data-testid="request-code-btn"
              >
                {loading ? 'Enviando...' : 'Enviar Código'}
              </Button>
            </form>
          )}

          {step === 2 && (
            <form onSubmit={handleVerifyCode} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="code">Código de Verificação</Label>
                <Input
                  id="code"
                  type="text"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  required
                  maxLength={6}
                  placeholder="000000"
                  className="text-center text-2xl tracking-widest font-mono"
                  data-testid="code-input"
                />
                <p className="text-xs text-muted-foreground text-center">
                  Enviado para: {email}
                </p>
              </div>
              <Button
                type="submit"
                className="w-full bg-[hsl(var(--brand-accent))] hover:bg-[hsl(var(--brand-accent-hover))]"
                disabled={loading}
                data-testid="verify-code-btn"
              >
                {loading ? 'Verificando...' : 'Verificar Código'}
              </Button>
              <Button
                type="button"
                variant="ghost"
                className="w-full"
                onClick={() => {
                  setStep(1);
                  setCode('');
                }}
                data-testid="resend-code-btn"
              >
                Reenviar código
              </Button>
            </form>
          )}

          {step === 3 && (
            <form onSubmit={handleResetPassword} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="new-password">Nova Senha</Label>
                <Input
                  id="new-password"
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  required
                  minLength={6}
                  data-testid="new-password-input"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="confirm-password">Confirmar Nova Senha</Label>
                <Input
                  id="confirm-password"
                  type="password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  required
                  minLength={6}
                  data-testid="confirm-password-input"
                />
              </div>
              <Button
                type="submit"
                className="w-full bg-[hsl(var(--brand-accent))] hover:bg-[hsl(var(--brand-accent-hover))]"
                disabled={loading}
                data-testid="reset-password-btn"
              >
                {loading ? 'Redefinindo...' : 'Redefinir Senha'}
              </Button>
            </form>
          )}

          <div className="mt-6 text-center">
            <Link
              to="/login"
              className="text-sm text-[hsl(var(--brand-accent))] hover:underline inline-flex items-center"
              data-testid="back-to-login-link"
            >
              <ArrowLeft className="h-4 w-4 mr-1" />
              Voltar para login
            </Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
