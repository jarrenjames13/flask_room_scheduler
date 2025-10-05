import { showToast } from "./toast.js";
import { Post, Get, Put, Delete, Patch } from "./api.js";
let selectedUserId = null;
let users = [];

document.addEventListener("DOMContentLoaded", () => {
  const sidebar = document.getElementById("sidebar");
  const enlargeBtn = document.getElementById("expand-sidebar");
  const minimizeBtn = document.getElementById("collapse-sidebar");
  const sidebarTitle = document.getElementById("sidebartitle");
  const sections = document.querySelectorAll("main section");
  const mainContent = document.getElementById("main-content");
  const navButtons = document.querySelectorAll(".sidebar-btn");

  // --- Sidebar collapse ---
  enlargeBtn.addEventListener("click", () => {
    sidebar.classList.add("sidebar-collapsed");
    mainContent.classList.add("main-collapsed");

    enlargeBtn.classList.add("hidden");
    minimizeBtn.classList.remove("hidden");
    sidebarTitle.classList.add("opacity-0", "scale-0", "hidden");
  });

  minimizeBtn.addEventListener("click", () => {
    sidebar.classList.remove("sidebar-collapsed");
    mainContent.classList.remove("main-collapsed");

    minimizeBtn.classList.add("hidden");
    enlargeBtn.classList.remove("hidden");
    sidebarTitle.classList.remove("opacity-0", "scale-0", "hidden");
  });

  // --- Default: show Dashboard ---
  const dashboardButton = document.getElementById("dashboard-btn");
  const dashboardSection = document.getElementById("dashboard");
  if (dashboardButton && dashboardSection) {
    dashboardButton.classList.add(
      "bg-gray-200",
      "text-red-700",
      "font-semibold"
    );
    dashboardSection.classList.remove("hidden");
  }

  // --- Show content on nav click ---
  navButtons.forEach((button) => {
    button.addEventListener("click", () => {
      const targetId = button.dataset.target;

      // Hide all sections
      sections.forEach((section) => section.classList.add("hidden"));

      // Show selected section
      const targetSection = document.getElementById(targetId);
      if (targetSection) {
        targetSection.classList.remove("hidden");
      }

      // Active button highlight
      navButtons.forEach((btn) =>
        btn.classList.remove("bg-gray-200", "text-red-700", "font-semibold")
      );
      button.classList.add("bg-gray-200", "text-red-700", "font-semibold");
    });
  });

  // --- User Management ---

  // DOM element references
  const userTableBody = document.getElementById("user-table-body");
  const emptyUserState = document.getElementById("emptyUserState");
  const userModal = document.getElementById("user-modal");
  const userForm = document.getElementById("user-form");
  const userModalTitle = document.getElementById("user-modal-title");
  const deleteModal = document.getElementById("delete-modal");
  const openAddUserBtn = document.getElementById("open-add-user");
  const closeUserModalBtn = document.getElementById("close-user-modal");
  const cancelDeleteBtn = document.getElementById("cancel-delete");
  const confirmDeleteBtn = document.getElementById("confirm-delete");
  const statusModal = document.getElementById("status-modal");
  const cancelStatusChangeBtn = document.getElementById("cancel-status-change");
  const confirmStatusChangeBtn = document.getElementById(
    "confirm-status-change"
  );

  // ===== API OPERATIONS =====

  /**
   * Fetch all users from the API
   */
  async function fetchUsers() {
    try {
      const res = await Get("/admin/users");
      users = res.data;
      if (users.length === 0) {
        userTableBody.classList.add("hidden");
        emptyUserState.classList.remove("hidden");
        showToast("No users found", "warning");
        return;
      }
      userTableBody.classList.remove("hidden");
      emptyUserState.classList.add("hidden");
      renderUsers();
      showToast("Users loaded successfully", "success");
    } catch (error) {
      const errorMessage =
        error.response?.data?.message || "Failed to load users";
      showToast(errorMessage, "error");
      console.error("Error fetching users:", error);
    }
  }

  /**
   * Create new user
   */
  async function createUser(userData) {
    try {
      const res = await Post("/admin/users/create", userData);
      if (res.success) {
        showToast("User created successfully", "success");
        fetchUsers();
        closeUserModal();
      } else {
        showToast(res.message || "Failed to create user", "error");
        console.log(res);
      }
    } catch (error) {
      const errorMessage =
        error.response?.data?.message || "Failed to create user";
      showToast(errorMessage, "error");
      console.error("Error creating user:", error);
    }
  }
  /**
   * Update existing user
   */
  async function updateUser(userId, userData) {
    if (!userId) return;
    try {
      const res = await Put(`/admin/users/update/${userId}`, userData);
      if (res.success) {
        showToast("User updated successfully", "success");
        fetchUsers();
        closeUserModal();
      } else {
        showToast(res.message || "Failed to update user", "error");
      }
    } catch (error) {
      const errorMessage =
        error.response?.data?.message || "Failed to update user";
      showToast(errorMessage, "error");
      console.error("Error updating user:", error);
    }
  }
  /**
   * Delete a user
   */
  async function deleteUser() {
    if (!selectedUserId) return;
    try {
      const res = await Delete(`/admin/users/delete/${selectedUserId}`);
      if (res.success) {
        showToast("User deleted successfully", "success");
        fetchUsers();
        closeDeleteModal();
      } else {
        showToast(res.message || "Failed to delete user", "error");
      }
    } catch (error) {
      const errorMessage =
        error.response?.data?.message || "Failed to delete user";
      showToast(errorMessage, "error");
      console.error("Error deleting user:", error);
    }
  }

  /**
   * Update user status (activate/deactivate)
   * @param {number} userId - The ID of the user to update
   * @param {boolean} isActive - The new status of the user
   */
  async function updateUserStatus(userId, isActive) {
    try {
      const res = await Patch(`/admin/users/status/${userId}`, {
        status: isActive ? "active" : "inactive",
      });
      if (res.success) {
        showToast(
          `User ${isActive ? "activated" : "deactivated"} successfully`,
          "success"
        );
        fetchUsers();
      } else {
        showToast(res.message || "Failed to update user status", "error");
      }
    } catch (error) {
      const errorMessage =
        error.response?.data?.message || "Failed to update user status";
      showToast(errorMessage, "error");
      console.error("Error updating user status:", error);
    }
  }

  // ===== UI RENDERING =====

  /**
   * Render users in the table
   */
  function renderUsers() {
    userTableBody.innerHTML = "";

    if (users.length === 0) {
      userTableBody.classList.add("hidden");
      emptyUserState.classList.remove("hidden");
      return;
    }

    userTableBody.classList.remove("hidden");
    emptyUserState.classList.add("hidden");

    users.forEach((user) => {
      const row = document.createElement("tr");
      row.className = "hover:bg-gray-50";

      // Format the status badge
      const statusBadge =
        user.status === "active"
          ? '<span class="px-2 py-1 bg-green-100 text-green-800 rounded-full text-xs">Active</span>'
          : '<span class="px-2 py-1 bg-red-100 text-red-800 rounded-full text-xs">Inactive</span>';

      row.innerHTML = `
  <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">${escapeHTML(
    user.id
  )}</td>
  <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${escapeHTML(
    user.full_name
  )}</td>
  <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${escapeHTML(
    user.email
  )}</td>
  <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700 capitalize">${escapeHTML(
    user.role
  )}</td>
  <td class="px-6 py-4 whitespace-nowrap text-left">${statusBadge}</td>
 
        <td class="px-6 py-4 whitespace-nowrap text-center select-none">
          <button class="edit-user-btn select-none text-blue-600 hover:text-blue-800 mx-1" data-id="${
            user.id
          }">
            <i class="fas fa-edit text-lg"></i>
          </button>
          <button class="status-user-btn select-none text-${
            user.status === "active" ? "green" : "gray"
          }-600 hover:text-${
        user.status === "active" ? "green" : "gray"
      }-800 mx-1" data-id="${user.id}">
          <i class="fas fa-${
            user.status === "active" ? "toggle-on" : "toggle-off"
          } text-lg"></i>
        </button>
          <button class="delete-user-btn select-none text-red-600 hover:text-red-800 mx-1" data-id="${
            user.id
          }">
            <i class="fas fa-trash-alt text-lg"></i>
          </button>
        </td>
      `;

      userTableBody.appendChild(row);
    });

    // Add event listeners to the action buttons
    addUserActionListeners();
  }
  /**
   * Format ISO date string to readable format
   */
  function formatDate(dateString) {
    try {
      const date = new Date(dateString);
      return date.toLocaleString("en-US", {
        year: "numeric",
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch (error) {
      return dateString;
    }
  }

  /**
   * Escape HTML to prevent XSS
   */
  function escapeHTML(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
  }
  /**
   * Add event listeners to edit and delete buttons
   */
  function addUserActionListeners() {
    // Edit user buttons
    document.querySelectorAll(".edit-user-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const userId = btn.dataset.id;
        editUser(userId);
      });
    });

    // Delete user buttons
    document.querySelectorAll(".delete-user-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const userId = btn.dataset.id;
        openDeleteConfirmation(userId);
      });
    });

    // Status toggle buttons
    document.querySelectorAll(".status-user-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const userId = btn.dataset.id;
        openStatusChangeConfirmation(userId);
      });
    });
  }

  // ===== MODAL FUNCTIONALITY =====

  /**
   * Open user modal in "add" mode
   */
  function openAddUserModal() {
    selectedUserId = null;
    userForm.reset();
    userModalTitle.innerHTML = '<i class="fas fa-user-plus mr-2"></i> Add User';
    document.getElementById("user-password").required = true;
    userModal.classList.remove("hidden");
  }

  /**
   * Open user modal in "edit" mode
   */
  function editUser(userId) {
    const user = users.find((u) => u.id == userId);
    if (!user) return;

    selectedUserId = userId;
    document.getElementById("user-id").value = user.id;
    document.getElementById("user-fullname").value = user.full_name;
    document.getElementById("user-email").value = user.email;
    document.getElementById("user-role").value = user.role;
    document.getElementById("user-password").required = false;

    userModalTitle.innerHTML =
      '<i class="fas fa-user-edit mr-2"></i> Edit User';
    userModal.classList.remove("hidden");
  }

  /**
   * Close user modal
   */
  function closeUserModal() {
    userModal.classList.add("hidden");
    userForm.reset();
  }

  /**
   * Open delete confirmation modal
   */
  function openDeleteConfirmation(userId) {
    selectedUserId = userId;
    deleteModal.classList.remove("hidden");
  }

  /**
   * Close delete confirmation modal
   */
  function closeDeleteModal() {
    deleteModal.classList.add("hidden");
    selectedUserId = null;
  }

  /**
   * Open status change confirmation modal
   */
  function openStatusChangeConfirmation(userId) {
    selectedUserId = userId;
    statusModal.classList.remove("hidden");
  }

  /**
   * Close status change confirmation modal
   */
  function closeStatusChangeModal() {
    statusModal.classList.add("hidden");
    selectedUserId = null;
  }

  // ===== FORM HANDLING =====

  /**
   * Handle user form submission (create or update)
   */
  // function handleUserFormSubmit(e) {
  //   e.preventDefault();

  //   const formData = new FormData(userForm);
  //   const userData = {
  //     full_name: formData.get("full_name"),
  //     email: formData.get("email"),
  //     role: formData.get("role"),
  //   };

  //   // Only include password if provided (required for new users)
  //   const password = formData.get("password");
  //   if (password) {
  //     userData.password = password;
  //   }

  //   createUser(userData);
  // }
  function handleUserFormSubmit(e) {
    e.preventDefault();

    const formData = new FormData(userForm);
    const userData = {
      full_name: formData.get("full_name"),
      email: formData.get("email"),
      role: formData.get("role"),
    };

    // Only include password if provided
    const password = formData.get("password");
    if (password && password.trim() !== "") {
      userData.password = password;
    }

    if (selectedUserId) {
      // Update existing user
      if (
        !userData.password &&
        document.getElementById("user-password").required
      ) {
        showToast("Password is required", "error");
        return;
      }
      updateUser(selectedUserId, userData);
    } else {
      // Create new user
      if (!userData.password) {
        showToast("Password is required for new users", "error");
        return;
      }
      createUser(userData);
    }
  }

  // ===== EVENT LISTENERS =====

  // User modal events
  openAddUserBtn.addEventListener("click", openAddUserModal);
  closeUserModalBtn.addEventListener("click", closeUserModal);
  userForm.addEventListener("submit", handleUserFormSubmit);

  // Delete modal events
  cancelDeleteBtn.addEventListener("click", closeDeleteModal);
  confirmDeleteBtn.addEventListener("click", deleteUser);

  // Status modal events
  cancelStatusChangeBtn.addEventListener("click", closeStatusChangeModal);
  confirmStatusChangeBtn.addEventListener("click", () => {
    const currentUser = users.find((u) => u.id == selectedUserId);
    if (currentUser) {
      // Toggle the current status
      const newStatus = currentUser.status === "active" ? "inactive" : "active";
      updateUserStatus(selectedUserId, newStatus === "active");
      closeStatusChangeModal();
    }
  });

  // Close modals when clicking outside
  userModal.addEventListener("click", (e) => {
    if (e.target === userModal) {
      closeUserModal();
    }
  });

  deleteModal.addEventListener("click", (e) => {
    if (e.target === deleteModal) {
      closeDeleteModal();
    }
  });
  statusModal.addEventListener("click", (e) => {
    if (e.target === statusModal) {
      closeStatusChangeModal();
    }
  });
  //close modals on ESC key
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (!userModal.classList.contains("hidden")) {
        closeUserModal();
      }
      if (!deleteModal.classList.contains("hidden")) {
        closeDeleteModal();
      }
      if (!statusModal.classList.contains("hidden")) {
        closeStatusChangeModal();
      }

    }
  });

  // Initial data loading
  fetchUsers();
  fetchBranches();



  // Branch Management
  let selectedBranchId = null;
  let branches = [];

  // DOM element references
  const branchTableBody = document.getElementById("branch-table-body");
  const emptyBranchState = document.getElementById("emptyBranchState");
  const branchModal = document.getElementById("branch-modal");
  const branchForm = document.getElementById("branch-form");
  const branchModalTitle = document.getElementById("branch-modal-title");
  const deleteBranchModal = document.getElementById("delete-branch-modal");
  const openAddBranchBtn = document.getElementById("open-add-branch");
  const closeBranchModalBtn = document.getElementById("close-branch-modal");
  const cancelBranchDeleteBtn = document.getElementById("cancel-branch-delete");
  const confirmBranchDeleteBtn = document.getElementById("confirm-branch-delete");
  const branchStatusModal = document.getElementById("branch-status-modal");
  const cancelBranchStatusChangeBtn = document.getElementById("cancel-branch-status-change");
  const confirmBranchStatusChangeBtn = document.getElementById("confirm-branch-status-change");

  // ===== API OPERATIONS =====
  /**
   * Fetch all branches from the API
   */
  async function fetchBranches() {
    try {
      const res = await Get("/admin/branches");
      branches = res.data;
      if (branches.length === 0) {
        branchTableBody.classList.add("hidden");
        emptyBranchState.classList.remove("hidden");
        showToast("No branches found", "warning");
        return;
      }
      branchTableBody.classList.remove("hidden");
      emptyBranchState.classList.add("hidden");
      renderBranches();
      showToast("Branches loaded successfully", "success");
    } catch (error) {
      const errorMessage =
        error.response?.data?.message || "Failed to load branches";
      console.error("Error fetching branches:", error);
      showToast(errorMessage, "error");
    }
  }

  /**
   * Create new branch
   */
  async function createBranch(branchData) {
    try {
      const res = await Post("/admin/branches/create", branchData);
      if (res.success) {
        showToast("Branch created successfully", "success");
        fetchBranches();
        closeBranchModal();
      } else {
        showToast(res.message || "Failed to create branch", "error");
        console.log(res);
      }
    } catch (error) {
      const errorMessage =
        error.response?.data?.message || "Failed to create branch";
      console.error("Error creating branch:", error);
      showToast(errorMessage, "error");
    }
  }
  
  /**
   * Update existing branch
   */
  async function updateBranch(branchId, branchData) {
    if (!branchId) return;
    try {
      const res = await Put(`/admin/branches/update/${branchId}`, branchData);
      if (res.success) {
        showToast("Branch updated successfully", "success");
        fetchBranches();
        closeBranchModal();
      } else {
        showToast(res.message || "Failed to update branch", "error");
      }
    } catch (error) {
      const errorMessage =
        error.response?.data?.message || "Failed to update branch";
      console.error("Error updating branch:", error);
      showToast(errorMessage, "error");
    }
  }
  
  /**
   * Delete a branch
   */
  async function deleteBranch() {
    if (!selectedBranchId) return;
    try {
      const res = await Delete(`/admin/branches/delete/${selectedBranchId}`);
      if (res.success) {
        showToast("Branch deleted successfully", "success");
        fetchBranches();
        closeDeleteBranchModal();
      } else {
        showToast(res.message || "Failed to delete branch", "error");
      }
    } catch (error) {
      const errorMessage =
        error.response?.data?.message || "Failed to delete branch";
      console.error("Error deleting branch:", error);
      showToast(errorMessage, "error");
    }
  }

  /**
   * Update branch status (activate/deactivate)
   */
  async function updateBranchStatus(branchId, isActive) {
    try {
      const res = await Patch(`/admin/branches/status/${branchId}`, {
        status: isActive ? "active" : "inactive",
      });
      if (res.success) {
        showToast(
          `Branch ${isActive ? "activated" : "deactivated"} successfully`,
          "success"
        );
        fetchBranches();
      } else {
        showToast(res.message || "Failed to update branch status", "error");
      }
    } catch (error) {
      const errorMessage =
        error.response?.data?.message || "Failed to update branch status";
      console.error("Error updating branch status:", error);
      showToast(errorMessage, "error");
    }
  }

  // ===== UI RENDERING =====
  /**
   * Render branches in the table
   */
  function renderBranches() {
    branchTableBody.innerHTML = "";

    if (branches.length === 0) {
      branchTableBody.classList.add("hidden");
      emptyBranchState.classList.remove("hidden");
      return;
    }

    branchTableBody.classList.remove("hidden");
    emptyBranchState.classList.add("hidden");

    branches.forEach((branch) => {
      const row = document.createElement("tr");
      row.className = "hover:bg-gray-50";

      // Format the status badge
      const statusBadge =
        branch.status === "active"
          ? '<span class="px-2 py-1 bg-green-100 text-green-800 rounded-full text-xs">Active</span>'
          : '<span class="px-2 py-1 bg-red-100 text-red-800 rounded-full text-xs">Inactive</span>';

      row.innerHTML = `
        <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">${escapeHTML(branch.id)}</td>
        <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${escapeHTML(branch.branch_name)}</td>
        <td class="px-6 py-4 whitespace-nowrap text-left">${statusBadge}</td>
        <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${formatDate(branch.created_at)}</td>
        <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-700">${formatDate(branch.updated_at)}</td>
        <td class="px-6 py-4 whitespace-nowrap text-center select-none">
          <button class="edit-branch-btn select-none text-blue-600 hover:text-blue-800 mx-1" data-id="${branch.id}">
            <i class="fas fa-edit text-lg"></i>
          </button>
          <button class="status-branch-btn select-none text-${branch.status === "active" ? "green" : "gray"}-600 hover:text-${branch.status === "active" ? "green" : "gray"}-800 mx-1" data-id="${branch.id}">
            <i class="fas fa-${branch.status === "active" ? "toggle-on" : "toggle-off"} text-lg"></i>
          </button>
          <button class="delete-branch-btn select-none text-red-600 hover:text-red-800 mx-1" data-id="${branch.id}">
            <i class="fas fa-trash-alt text-lg"></i>
          </button>
        </td>
      `;

      branchTableBody.appendChild(row);
    });

    // Add event listeners to the action buttons
    addBranchActionListeners();
  }
  
  /**
   * Add event listeners for branch actions
   */
  function addBranchActionListeners() {
    // Edit branch buttons
    document.querySelectorAll(".edit-branch-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const branchId = btn.dataset.id;
        editBranchModal(branchId);
      });
    });

    // Delete branch buttons
    document.querySelectorAll(".delete-branch-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const branchId = btn.dataset.id;
        openDeleteBranchModal(branchId);
      });
    });

    // Status toggle buttons
    document.querySelectorAll(".status-branch-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const branchId = btn.dataset.id;
        openBranchStatusChangeModal(branchId);
      });
    });
  }

  // ===== MODAL FUNCTIONALITY =====
  /**
   * Open branch modal in "add" mode
   */
  function openAddBranchModal() {
    selectedBranchId = null;
    branchForm.reset();
    branchModalTitle.innerHTML = '<i class="fas fa-plus mr-2"></i> Add Branch';
    branchModal.classList.remove("hidden");
  }

  /**
   * Open branch modal in "edit" mode
   */
  function editBranchModal(branchId) {
    const branch = branches.find((b) => b.id == branchId);
    if (!branch) return;

    selectedBranchId = branchId;
    document.getElementById("branch-id").value = branch.id;
    document.getElementById("branch-name").value = branch.branch_name;

    branchModalTitle.innerHTML = '<i class="fas fa-edit mr-2"></i> Edit Branch';
    branchModal.classList.remove("hidden");
  }

  /**
   * Close branch modal
   */
  function closeBranchModal() {
    branchModal.classList.add("hidden");
    branchForm.reset();
  }

  /**
   * Open delete branch confirmation modal
   */
  function openDeleteBranchModal(branchId) {
    selectedBranchId = branchId;
    deleteBranchModal.classList.remove("hidden");
  }

  /**
   * Close delete branch confirmation modal
   */
  function closeDeleteBranchModal() {
    deleteBranchModal.classList.add("hidden");
    selectedBranchId = null;
  }

  /**
   * Open branch status change confirmation modal
   */
  function openBranchStatusChangeModal(branchId) {
    selectedBranchId = branchId;
    branchStatusModal.classList.remove("hidden");
  }

  /**
   * Close branch status change confirmation modal
   */
  function closeBranchStatusChangeModal() {
    branchStatusModal.classList.add("hidden");
    selectedBranchId = null;
  }

  // ===== FORM HANDLING =====
  /**
   * Handle branch form submission (create or update)
   */
  function handleBranchFormSubmit(e) {
    e.preventDefault();

    const formData = new FormData(branchForm);
    const branchData = {
      branch_name: formData.get("branch_name")
    };

    if (selectedBranchId) {
      // Update existing branch
      updateBranch(selectedBranchId, branchData);
    } else {
      // Create new branch
      createBranch(branchData);
    }
  }

  // ===== EVENT LISTENERS =====
  // Branch modal events
  openAddBranchBtn.addEventListener("click", openAddBranchModal);
  closeBranchModalBtn.addEventListener("click", closeBranchModal);
  branchForm.addEventListener("submit", handleBranchFormSubmit);

  // Delete modal events
  cancelBranchDeleteBtn.addEventListener("click", closeDeleteBranchModal);
  confirmBranchDeleteBtn.addEventListener("click", deleteBranch);

  // Status modal events
  cancelBranchStatusChangeBtn.addEventListener("click", closeBranchStatusChangeModal);
  confirmBranchStatusChangeBtn.addEventListener("click", () => {
    const currentBranch = branches.find((b) => b.id == selectedBranchId);
    if (currentBranch) {
      // Toggle the current status
      const newStatus = currentBranch.status === "active" ? "inactive" : "active";
      updateBranchStatus(selectedBranchId, newStatus === "active");
      closeBranchStatusChangeModal();
    }
  });

  // Close modals when clicking outside
  branchModal.addEventListener("click", (e) => {
    if (e.target === branchModal) {
      closeBranchModal();
    }
  });

  deleteBranchModal.addEventListener("click", (e) => {
    if (e.target === deleteBranchModal) {
      closeDeleteBranchModal();
    }
  });

  branchStatusModal.addEventListener("click", (e) => {
    if (e.target === branchStatusModal) {
      closeBranchStatusChangeModal();
    }
  });


  //close modals on ESC key
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (!branchModal.classList.contains("hidden")) {
        closeBranchModal();
      }
      if (!deleteBranchModal.classList.contains("hidden")) {
        closeDeleteBranchModal();
      }
      if (!branchStatusModal.classList.contains("hidden")) {
        closeBranchStatusChangeModal();
      }
    }
  });


});
