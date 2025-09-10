import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';

interface User {
    id: number;
    email: string;
    name: string;
    role: string;
    is_active: boolean;
}

interface AuthContextType {
    user: User | null;
    authToken: string | null;
    loading: boolean;
    login: (email: string, password: string) => Promise<void>;
    register: (name: string, email: string, password: string, role: string) => Promise<void>;
    googleLogin: (credential: string) => Promise<void>;
    logout: () => void;
    isAuthenticated: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

interface AuthProviderProps {
    children: React.ReactNode;
}

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
    const [user, setUser] = useState<User | null>(null);
    const [authToken, setAuthToken] = useState<string | null>(localStorage.getItem('authToken'));
    const [loading, setLoading] = useState<boolean>(true);
    const navigate = useNavigate();
    const location = useLocation();

    const clearAuthData = () => {
        setUser(null);
        setAuthToken(null);
        localStorage.removeItem('authToken');
        console.log('Auth data cleared.');
    };

    const fetchUser = useCallback(async (token: string) => {
        if (!token) {
            clearAuthData();
            setLoading(false);
            return;
        }

        try {
            console.log('Fetching user data with token...');
            const response = await fetch(`${API_BASE_URL}/api/v1/auth/me`, {
                headers: { 
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json'
                }
            });

            if (response.ok) {
                const userData = await response.json();
                setUser(userData);
                setAuthToken(token);
                localStorage.setItem('authToken', token);
                console.log('User data fetched successfully:', userData);
            } else if (response.status === 401) {
                console.error('Token expired or invalid');
                clearAuthData();
            } else {
                console.error('Failed to fetch user data:', response.statusText);
                clearAuthData();
            }
        } catch (error) {
            console.error('Error fetching user data:', error);
            clearAuthData();
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        const storedToken = localStorage.getItem('authToken');
        if (storedToken) {
            fetchUser(storedToken);
        } else {
            setLoading(false);
        }
    }, [fetchUser]);

    const handleAuthResponse = async (response: Response) => {
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            console.error('API response error:', errorData);
            const errorMessage = errorData.detail || errorData.message || 'Authentication failed';
            throw new Error(errorMessage);
        }
        
        const data = await response.json();
        const token = data.access_token;
        
        if (!token) {
            throw new Error('No access token received from server');
        }
        
        // Set token immediately and fetch user data
        setAuthToken(token);
        localStorage.setItem('authToken', token);
        await fetchUser(token);
    };

    const login = async (email: string, password: string) => {
        try {
            console.log('Attempting login...');
            setLoading(true);

            const response = await fetch(`${API_BASE_URL}/api/v1/auth/login`, {
                method: "POST",
                headers: { "Content-Type": "application/x-www-form-urlencoded" },
                body: new URLSearchParams({
                    username: email,
                    password,
                }),
            });
            
            await handleAuthResponse(response);
            console.log('Login successful');
        } catch (error) {
            console.error('Login request failed:', error);
            throw error;
        } finally {
            setLoading(false);
        }
    };
    
    const register = async (name: string, email: string, password: string, role: string) => {
        try {
            console.log('Attempting registration...');
            setLoading(true);
            
            const response = await fetch(`${API_BASE_URL}/api/v1/auth/register`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    name,
                    email,
                    password,
                    role
                }),
            });

            if (response.ok) {
                console.log('Registration successful');
                // After successful registration, automatically log in
                await login(email, password);
            } else {
                const errorData = await response.json().catch(() => ({}));
                const errorMessage = errorData.detail || errorData.message || 'Registration failed';
                throw new Error(errorMessage);
            }
        } catch (error) {
            console.error('Registration failed:', error);
            throw error;
        } finally {
            setLoading(false);
        }
    };

    const googleLogin = async (idToken: string) => {
        try {
            console.log('Attempting Google login...');
            setLoading(true);
            
            const response = await fetch(`${API_BASE_URL}/api/v1/auth/google-login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ id_token: idToken }),
            });

            await handleAuthResponse(response);
            console.log('Google login successful');
        } catch (error) {
            console.error('Google login failed:', error);
            throw error;
        } finally {
            setLoading(false);
        }
    };

    const logout = () => {
        console.log('Logging out...');
        clearAuthData();
        const from = location.pathname;
        navigate('/login', { state: { from }, replace: true });
    };

    const value = {
        user,
        authToken,
        loading,
        login,
        register,
        googleLogin,
        logout,
        isAuthenticated: !!authToken && !!user,
    };

    return (
        <AuthContext.Provider value={value}>
            {children}
        </AuthContext.Provider>
    );
};

export const useAuth = () => {
    const context = useContext(AuthContext);
    if (context === undefined) {
        throw new Error('useAuth must be used within an AuthProvider');
    }
    return context;
};