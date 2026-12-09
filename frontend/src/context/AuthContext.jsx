import { createContext, useContext, useEffect, useState } from "react";

const STORAGE_KEY = "lfd_part1_session";
const REGISTERED_USERS_KEY = "lfd_part1_users";

const DEMO_USER = {
  id: "USR-DEMO-001",
  name: "Detective Demo User",
  email: "detective.demo@lostfound.local",
  role: "Investigator (Demo Account)",
  joinedAt: "2026-12-09",
  isDemo: true,
};

const AuthContext = createContext(null);

function readStoredSession() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function readRegisteredUsers() {
  try {
    const raw = localStorage.getItem(REGISTERED_USERS_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => readStoredSession());

  useEffect(() => {
    try {
      if (user) {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(user));
      } else {
        localStorage.removeItem(STORAGE_KEY);
      }
    } catch {
      // Ignore storage quota errors in restricted browsers.
    }
  }, [user]);

  function login({ email, password }) {
    const normalizedEmail = email.trim().toLowerCase();
    if (!normalizedEmail || !password || password.length < 6) {
      throw new Error("Please enter a valid email and a password of at least 6 characters.");
    }

    const users = readRegisteredUsers();
    const existing = users.find((u) => u.email.toLowerCase() === normalizedEmail);

    if (existing) {
      if (existing.password !== password) {
        throw new Error("Incorrect password for this local demonstration account.");
      }
      const sessionUser = {
        id: existing.id,
        name: existing.name,
        email: existing.email,
        role: "Community Member",
        joinedAt: existing.joinedAt,
        isDemo: true,
      };
      setUser(sessionUser);
      return sessionUser;
    }

    // Allow clean Part 1 session sign-in even before registering if credentials meet format.
    const fallbackName = normalizedEmail
      .split("@")[0]
      .replace(/[._-]+/g, " ")
      .replace(/\b\w/g, (ch) => ch.toUpperCase());

    const sessionUser = {
      id: `USR-${Date.now().toString(36).toUpperCase()}`,
      name: fallbackName || "Detective Member",
      email: normalizedEmail,
      role: "Local Session User",
      joinedAt: new Date().toISOString().slice(0, 10),
      isDemo: true,
    };
    setUser(sessionUser);
    return sessionUser;
  }

  function register({ name, email, password }) {
    const cleanName = name.trim();
    const normalizedEmail = email.trim().toLowerCase();

    if (cleanName.length < 2) {
      throw new Error("Name must be at least 2 characters.");
    }
    if (!normalizedEmail.includes("@")) {
      throw new Error("Please enter a valid email address.");
    }
    if (!password || password.length < 6) {
      throw new Error("Password must be at least 6 characters.");
    }

    const users = readRegisteredUsers();
    const duplicate = users.find((u) => u.email.toLowerCase() === normalizedEmail);
    if (duplicate) {
      throw new Error("An account with this email already exists locally. Please log in.");
    }

    const newUserRecord = {
      id: `USR-${Date.now().toString(36).toUpperCase()}`,
      name: cleanName,
      email: normalizedEmail,
      password,
      joinedAt: new Date().toISOString().slice(0, 10),
    };

    try {
      localStorage.setItem(REGISTERED_USERS_KEY, JSON.stringify([...users, newUserRecord]));
    } catch {
      // Ignore storage error.
    }

    const sessionUser = {
      id: newUserRecord.id,
      name: newUserRecord.name,
      email: newUserRecord.email,
      role: "Community Member",
      joinedAt: newUserRecord.joinedAt,
      isDemo: true,
    };
    setUser(sessionUser);
    return sessionUser;
  }

  function loginDemoUser() {
    setUser(DEMO_USER);
    return DEMO_USER;
  }

  function logout() {
    setUser(null);
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: Boolean(user),
        login,
        register,
        loginDemoUser,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return ctx;
}

