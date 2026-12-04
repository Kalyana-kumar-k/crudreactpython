import React, { useEffect, useState, useMemo } from "react";
import {
  UserRoundPlus,
  UserPen,
  UserMinus,
  Loader,
  MessageCircleX,
} from "lucide-react";
import Usermodal from "./Usermodal";

import pic from "../assets/user.png";

const RING_COLORS = [
  "ring-red-500",
  "ring-blue-500",
  "ring-green-500",
  "ring-yellow-500",
  "ring-purple-500",
  "ring-pink-500",
];

const Usersui = () => {
  const [users, setUsers] = useState([]);
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(true);
  const [isOpen, setIsopen] = useState(false);
  const [editUser, setEditUser] = useState(null);

  /* choose image ring color function */
  const userRingMap = useMemo(() => {
    const map = {};
    users.forEach((user) => {
      const randomIndex = Math.floor(Math.random() * RING_COLORS.length);
      map[user.email] = RING_COLORS[randomIndex];
    });
    return map;
  }, [users]);

  // Add this line at the top of your React component file
  const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

  /* Read data */
  useEffect(() => {
    const fetchApi = async () => {
      try {
        const response = await fetch(`${API_URL}/read`, {
          method: "GET",
          headers: { "Content-Type": "application/json" },
        });
        const data = await response.json();

        if (response.ok) {
          setUsers(data);
        } else {
          throw new Error(data.detail || "Search proper data");
        }
      } catch (error) {
        setErr(error.message);
      } finally {
        setLoading(false);
      }
    };
    fetchApi();
  }, []);

  /* Delete data */
  const handleDelete = async (email) => {
    setLoading(true);
    setErr(null);
    try {
      const response = await fetch(
        `${API_URL}/del/${encodeURIComponent(email)}`,
        { method: "DELETE" },
      );
      const data = await response.json().catch(() => ({}));
      console.log(data);
      if (response.ok) {
        setUsers((prevUsers) => prevUsers.filter((u) => u.email !== email));
        alert(data.message || "User Deleted Successfully");
      } else {
        throw new Error(
          data.detail || `Request failed with status ${response.status}`,
        );
      }
    } catch (error) {
      setErr(error.message);
    } finally {
      setLoading(false);
    }
  };

  /* Add new User */
  const onAddUser = async (formData) => {
    const payload = {
      username: formData.username.trim(),
      email: formData.email.trim(),
      password: formData.password,
    };
    try {
      const response = await fetch(`${API_URL}/add`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(errorData.detail || `Server error: ${response.status}`);
      }
      setUsers((prevUsers) => [...prevUsers, data.user]);
      alert("Add new user successfully");
      console.log(data);
      return data;
    } catch (err) {
      // Re-throw so Addusermodal can catch it and show an error banner
      throw new Error(err.message || "Could not connect to the server.");
    }
  };

  /* update user */
  const onUpdateUser = async (formData) => {
    const originalEmail = editUser.email;
    const payload = {
      username: formData.username.trim(),
      email: formData.email.trim(),
      ...(formData.password && { password: formData.password }),
    };

    try {
      const response = await fetch(
        `${API_URL}/update/${encodeURIComponent(originalEmail)}`,
        {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        },
      );
      const data = await response.json();
      console.log(data);

      if (!response.ok) {
        throw new Error(data.detail || `Server Error : ${response.status}`);
      }
      setUsers((prevUsers) =>
        prevUsers.map((u) =>
          u.email === originalEmail ? data.user || { ...u, ...payload } : u,
        ),
      );
      alert("User updated successfully");
      return data;
    } catch (err) {
      throw new Error(err.message || "Could not update user");
    }
  };

  /* Modal open close helper functions */
  const openAddModal = () => {
    setEditUser(null);
    setIsopen(true);
  };

  const openEditModal = (user) => {
    setEditUser(user);
    setIsopen(true);
  };

  const handleCloseModal = () => {
    setIsopen(false);
    setEditUser(null);
  };

  if (loading) {
    return (
      <div className="w-full min-h-screen flex justify-center items-center animate-spin">
        <Loader color="#57a8e5" size={200} />
      </div>
    );
  } else if (err) {
    return (
      <div className="w-full min-h-screen p-3 flex justify-center items-center">
        <div className="p-3 bg-red-100 rounded text-red-800 flex flex-col items-center gap-4 sm:flex-row">
          <MessageCircleX color="#a54545" size={30} />
          <p>{err}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="w-full min-h-screen bg-slate-950">
      {/* User modal for add/update */}
      <Usermodal
        isOpen={isOpen}
        onClose={handleCloseModal}
        onAddUser={onAddUser}
        onUpdateUser={onUpdateUser}
        initialData={editUser}
      />

      {/* Full-width Navbar */}
      <header className="w-full h-16 px-4 sm:px-6 flex justify-between items-center bg-gray-900 border-b border-slate-800">
        <h1 className="text-lg font-semibold text-white truncate">
          User management system
        </h1>
        <button
          type="button"
          onClick={openAddModal}
          title="New user"
          aria-label="Add new user"
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-md hover:bg-blue-700 transition cursor-pointer shrink-0"
        >
          <UserRoundPlus className="w-4 h-4" />
          <span className="hidden sm:inline">Add User</span>
        </button>
      </header>

      {/* User Cards Grid */}
      <section className="w-full p-4 sm:p-6 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-5">
        {users.map((user, i) => (
          <div
            key={user.email || i}
            className="w-full p-4 rounded-xl bg-slate-900/90 border border-slate-800 
        hover:border-fuchsia-500/70 transition-all duration-200 shadow-lg shadow-black/20
        flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4"
          >
            {/* Avatar, username, and email */}
            <div className="flex items-center gap-3.5 min-w-0 w-full sm:w-auto">
              <img
                className={`w-12 h-12 sm:w-14 sm:h-14 rounded-full object-cover shrink-0 
                  bg-slate-500 ring-2 ${userRingMap[user.email]}`}
                src={user.photo || pic}
                alt="User profile avatar"
              />
              <div className="min-w-0 flex-1">
                <p className="text-slate-100 font-semibold text-base truncate">
                  @{user.username}
                </p>
                <p className="text-slate-400 text-sm truncate">{user.email}</p>
              </div>
            </div>

            {/* Action buttons */}
            <div className="flex items-center gap-2 w-full sm:w-auto justify-end pt-2 sm:pt-0 border-t sm:border-t-0 border-slate-800/80">
              <button
                className="p-2 rounded-lg bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 
            hover:bg-emerald-500 hover:text-white transition-colors duration-200 cursor-pointer"
                type="button"
                aria-label="Edit user"
                onClick={() => openEditModal(user)}
              >
                <UserPen className="w-4 h-4 sm:w-5 sm:h-5" />
              </button>
              <button
                className="p-2 rounded-lg bg-rose-500/10 text-rose-400 border border-rose-500/20 
            hover:bg-rose-500 hover:text-white transition-colors duration-200 cursor-pointer"
                type="button"
                aria-label="Delete user"
                onClick={() => handleDelete(user.email)}
              >
                <UserMinus className="w-4 h-4 sm:w-5 sm:h-5" />
              </button>
            </div>
          </div>
        ))}
      </section>
    </div>
  );
};

export default Usersui;
