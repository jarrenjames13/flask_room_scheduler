import { showToast } from "./toast.js";
import { Get, Post, Put, Delete } from "./api.js";

document.addEventListener("DOMContentLoaded", () => {
  // Global variables
  let calendar;
  let selectedEvent = null;
  let teachers = [];
  let rooms = [];
  let branches = [];
  let selectedBranchId = null;
  let isRecurring = false;
  
  // DOM elements
  const calendarEl = document.getElementById("calendar");
  const scheduleModal = document.getElementById("schedule-modal");
  const scheduleForm = document.getElementById("schedule-form");
  const deleteModal = document.getElementById("delete-schedule-modal");
  const recurringOptions = document.getElementById("recurring-options");
  const recurringDeleteOptions = document.getElementById("recurring-delete-options");
  const endDateContainer = document.getElementById("end-date-container");
  
  // Buttons
  const createScheduleBtn = document.getElementById("create-schedule-btn");
  const createRecurringBtn = document.getElementById("create-recurring-btn");
  const closeScheduleModalBtn = document.getElementById("close-schedule-modal");
  const cancelScheduleDeleteBtn = document.getElementById("cancel-schedule-delete");
  const confirmScheduleDeleteBtn = document.getElementById("confirm-schedule-delete");
  
  // Initialize the FullCalendar
  function initializeCalendar() {
    if (!calendarEl) return;
    
    // Add CSS for pointer cursor to calendar
    const style = document.createElement('style');
    style.innerHTML = `
      .fc-event, .fc-day-grid-event, .fc-time-grid-event, .fc-daygrid-day,
      .fc-timegrid-slot, .fc-daygrid-day-number, .fc-col-header-cell,
      .fc-day, .fc-day-top, .fc-day-number, .fc-daygrid-day-top,
      .fc-timegrid-col-frame, .fc-timegrid-slot-lane {
        cursor: pointer !important;
      }
    `;
    document.head.appendChild(style);
    
    calendar = new FullCalendar.Calendar(calendarEl, {
      initialView: 'timeGridWeek',
      headerToolbar: {
        left: 'prev,next today',
        center: 'title',
        right: 'dayGridMonth,timeGridWeek,timeGridDay'
      },
      allDaySlot: false,
      slotMinTime: '07:00:00',
      slotMaxTime: '22:00:00',
      expandRows: true,
      height: 'auto',
      stickyHeaderDates: true,
      navLinks: true,
      
      // Add click-and-drag selection functionality
      selectable: true,            // 👈 Enables click-and-drag selection
      selectMirror: true,          // Shows the selection highlight
      unselectAuto: true,          // Deselects when clicking outside
      editable: false,             // Prevent drag/drop if not implemented
      
      // New select handler for click-and-drag
      select: function(info) {
        // info.start and info.end are Date objects
        const startDate = info.start;
        const endDate = info.end;

        // Open create modal with prefilled values
        openCreateModal(startDate);

        // Prefill the start and end times
        document.getElementById('schedule-start').value = formatTimeForInput(startDate);
        document.getElementById('schedule-end').value = formatTimeForInput(endDate);
      },
      
      businessHours: {
        daysOfWeek: [1, 2, 3, 4, 5, 6], // Monday - Saturday
        startTime: '08:00',
        endTime: '20:00',
      },
      eventTimeFormat: {
        hour: '2-digit',
        minute: '2-digit',
        meridiem: false,
        hour12: false
      },
      eventColor: '#be123c', // Red-700
      dayMaxEventRows: true, // Allow "more" link when too many events
      eventMaxStack: 3,      // Limit number of events shown per day in month view
      views: {
        dayGridMonth: {
          eventTimeFormat: {
            hour: '2-digit',
            minute: '2-digit',
            omitZeroMinute: true,
            meridiem: false,
            hour12: false
          }
        }
      },
      eventClick: function(info) {
        handleEventClick(info.event);
      },
      dateClick: function(info) {
        openCreateModal(info.date);
      },
      events: fetchEvents,
      eventContent: function(arg) {
        // For month view, use a more compact display
        if (arg.view.type === 'dayGridMonth') {
          return {
            html: `
              <div class="fc-event-main-frame" style="overflow:hidden; white-space:nowrap; text-overflow:ellipsis;">
                <div class="fc-event-title-container">
                  <div class="fc-event-title font-medium text-xs">${arg.event.title}</div>
                  <div class="fc-event-time text-xs">${arg.timeText}</div>
                </div>
              </div>
            `
          };
        } else {
          // Keep your existing rendering for other views
          return {
            html: `
              <div class="fc-event-time">${arg.timeText}</div>
              <div class="fc-event-title-container">
                <div class="fc-event-title font-bold">${arg.event.title}</div>
                <div class="fc-event-title text-xs">Teacher: ${arg.event.extendedProps.teacherName || 'N/A'}</div>
                <div class="fc-event-title text-xs">Room: ${arg.event.extendedProps.roomName || 'N/A'}</div>
              </div>
            `
          };
        }
      }
    });
    
    calendar.render();
  }
  
  // Fetch events from API
  async function fetchEvents(info, successCallback, failureCallback) {
    try {
      const res = await Get('/admin/schedules');
      if (res.success) {
        // First fetch all rooms to have branch data available
        const roomsResponse = await Get('/admin/rooms');
        const allRooms = roomsResponse.success ? roomsResponse.data : [];
        
        const events = res.data.map(schedule => {
          // Find the room to get its branch
          const room = allRooms.find(r => r.id == schedule.room_id) || {};
          
          return {
            id: schedule.id,
            title: schedule.title,
            start: `${schedule.schedule_date}T${schedule.start_time}`,
            end: `${schedule.schedule_date}T${schedule.end_time}`,
            extendedProps: {
              description: schedule.description,
              teacherId: schedule.teacher_id,
              teacherName: schedule.teacher_name,
              roomId: schedule.room_id,
              roomName: schedule.room_name,
              branchId: room.branch_id, // Add branch information
              status: schedule.status,
              recurrenceId: schedule.recurrence_id
            }
          };
        });
        
        successCallback(events);
        return events;
      } else {
        failureCallback(new Error(res.message || 'Failed to load schedules'));
        showToast(res.message || 'Failed to load schedules', 'error');
        return [];
      }
    } catch (error) {
      failureCallback(error);
      console.error("Error fetching events:", error);
      showToast("Error loading schedules", "error");
      return [];
    }
  }
  
  // Load teachers for dropdown
  async function loadTeachers() {
    try {
      const res = await Get('/admin/users');
      if (res.success) {
        teachers = res.data.filter(user => user.status === 'active');
        
        const teacherSelect = document.getElementById('schedule-teacher');
        const teacherFilter = document.getElementById('teacher-filter');
        
        // Clear existing options
        teacherSelect.innerHTML = '<option value="">Select a teacher...</option>';
        teacherFilter.innerHTML = '<option value="all">All Teachers</option>';
        
        // Add teacher options
        teachers.forEach(teacher => {
          const option = new Option(teacher.full_name, teacher.id);
          teacherSelect.appendChild(option);
          
          const filterOption = new Option(teacher.full_name, teacher.id);
          teacherFilter.appendChild(filterOption);
        });
      }
    } catch (error) {
      console.error("Error loading teachers:", error);
      showToast("Failed to load teachers", "error");
    }
  }
  
  // Load branches for dropdown
  async function loadBranches() {
    try {
      const res = await Get('/admin/branches');
      if (res.success) {
        branches = res.data.filter(branch => branch.status === 'active');
        
        const branchSelect = document.getElementById('schedule-branch');
        const branchFilter = document.getElementById('schedule-branch-filter'); 
        
        // Clear existing options with placeholder
        if (branchSelect) branchSelect.innerHTML = '<option value="">Select a branch...</option>';
        if (branchFilter) branchFilter.innerHTML = '<option value="all">All Branches</option>';
        
        // Add branch options
        branches.forEach(branch => {
          if (branchSelect) {
            const option = new Option(branch.branch_name, branch.id);
            branchSelect.appendChild(option);
          }
          
          if (branchFilter) {
            const filterOption = new Option(branch.branch_name, branch.id);
            branchFilter.appendChild(filterOption);
          }
        });
      }
    } catch (error) {
      console.error("Error loading branches:", error);
      showToast("Failed to load branches", "error");
    }
  }
  
  // Load rooms for dropdown
  async function loadRooms() {
    try {
      const res = await Get('/admin/rooms');
      if (res.success) {
        // Store all rooms
        rooms = res.data.filter(room => room.status === 'active');
        
        const roomSelect = document.getElementById('schedule-room');
        const roomFilter = document.getElementById('room-filter');
        
        if (!roomSelect || !roomFilter) return;
        
        // Clear existing options
        roomSelect.innerHTML = '';
        roomFilter.innerHTML = '<option value="all">All Rooms</option>';
        
        // Filter rooms by selected branch if applicable
        let filteredRoomsForSelect = rooms;
        if (selectedBranchId && selectedBranchId !== 'all') {
          filteredRoomsForSelect = rooms.filter(room => room.branch_id == selectedBranchId);
        }
        
        // For form select, show only rooms from selected branch
        filteredRoomsForSelect.forEach(room => {
          const option = new Option(room.room_name, room.id);
          roomSelect.appendChild(option);
        });
        
        // Get the current branch filter value for the filter dropdown
        const branchFilter = document.getElementById('schedule-branch-filter');
        const filterBranchId = branchFilter ? branchFilter.value : 'all';
        
        // For filter dropdown, show rooms based on filter branch selection
        if (filterBranchId === 'all') {
          // Show all rooms in filter
          rooms.forEach(room => {
            const option = new Option(room.room_name, room.id);
            roomFilter.appendChild(option);
          });
        } else {
          // Show only rooms from selected branch in filter
          const filteredRoomsForFilter = rooms.filter(room => room.branch_id == filterBranchId);
          filteredRoomsForFilter.forEach(room => {
            const option = new Option(room.room_name, room.id);
            roomFilter.appendChild(option);
          });
        }
      }
    } catch (error) {
      console.error("Error loading rooms:", error);
      showToast("Failed to load rooms", "error");
    }
  }
  
  // Handle event click (open edit modal)
  function handleEventClick(event) {
    selectedEvent = event;
    
    // Set form values
    document.getElementById('schedule-id').value = event.id;
    document.getElementById('schedule-title').value = event.title;
    document.getElementById('schedule-teacher').value = event.extendedProps.teacherId;
    
    // We will set branch and then room based on room details
    if (rooms.length) {
      const room = rooms.find(r => r.id == event.extendedProps.roomId);
      if (room) {
        selectedBranchId = room.branch_id;
        document.getElementById('schedule-branch').value = room.branch_id;
        // Reload rooms filtered by this branch
        loadRoomsForBranch(selectedBranchId);
        
        // Set the room after a short delay to ensure rooms are loaded
        setTimeout(() => {
          document.getElementById('schedule-room').value = event.extendedProps.roomId;
        }, 100);
      }
    }
    
    const startDate = new Date(event.start);
    document.getElementById('schedule-date').value = formatDateForInput(startDate);
    
    document.getElementById('schedule-start').value = formatTimeForInput(startDate);
    document.getElementById('schedule-end').value = formatTimeForInput(new Date(event.end));
    document.getElementById('schedule-description').value = event.extendedProps.description || '';
    
    // Update modal title
    const modalTitle = document.getElementById('schedule-modal-title');
    modalTitle.innerHTML = '<i class="fas fa-edit mr-2"></i> Edit Schedule';
    
    // Create delete button
    const deleteButton = document.createElement('button');
    deleteButton.type = 'button';
    deleteButton.className = 'ml-auto text-red-600 hover:text-red-800 focus:outline-none';
    deleteButton.innerHTML = '<i class="fas fa-trash-alt"></i>';
    deleteButton.addEventListener('click', function(e) {
      e.preventDefault();
      e.stopPropagation();
      
      // Save a reference to the selected event before closing the modal
      const eventToDelete = selectedEvent;
      
      // Close the schedule modal
      scheduleModal.classList.add('hidden');
      scheduleForm.reset();
      
      // Use the saved reference instead of the global selectedEvent
      setTimeout(() => {
        selectedEvent = eventToDelete;  // Restore the selected event
        openDeleteModal();
      }, 100);
    });
    
    // Remove any existing delete button before adding a new one
    const existingButton = modalTitle.querySelector('button');
    if (existingButton) {
      modalTitle.removeChild(existingButton);
    }
    
    // Add the delete button
    modalTitle.appendChild(deleteButton);
    
    // Hide recurring options for editing
    recurringOptions.classList.add('hidden');
    endDateContainer.classList.add('hidden');
    isRecurring = false;
    
    // Show the modal
    scheduleModal.classList.remove('hidden');
  }
  
  // Open create modal
  function openCreateModal(date = null) {
    selectedEvent = null;
    scheduleForm.reset();
    
    // Set default date if provided
    if (date) {
      document.getElementById('schedule-date').value = formatDateForInput(date);
      
      // Set default time (rounded to nearest half hour)
      const hours = date.getHours();
      const minutes = date.getMinutes() >= 30 ? 30 : 0;
      const startTime = `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}`;
      const endTime = `${String(hours + 1).padStart(2, '0')}:${String(minutes).padStart(2, '0')}`;
      
      document.getElementById('schedule-start').value = startTime;
      document.getElementById('schedule-end').value = endTime;
    } else {
      // Default to today
      document.getElementById('schedule-date').value = formatDateForInput(new Date());
    }
    
    // Reset branch and room selection to placeholder
    const branchSelect = document.getElementById('schedule-branch');
    if (branchSelect) {
      branchSelect.value = '';
      selectedBranchId = null;
    }
    
    // Reset room dropdown (will only show placeholder)
    loadRoomsForBranch(null);
    
    // Update modal title
    document.getElementById('schedule-modal-title').innerHTML = '<i class="fas fa-calendar-plus mr-2"></i> Create Schedule';
    
    // Hide recurring options initially
    recurringOptions.classList.add('hidden');
    endDateContainer.classList.add('hidden');
    isRecurring = false;
    
    // Show the modal
    scheduleModal.classList.remove('hidden');
  }
  
  // Open recurring create modal
  function openRecurringModal() {
    selectedEvent = null;
    scheduleForm.reset();
    
    // Default to today
    const today = new Date();
    document.getElementById('schedule-date').value = formatDateForInput(today);
    
    // Set end date to 1 month from now
    const endDate = new Date(today);
    endDate.setMonth(today.getMonth() + 1);
    document.getElementById('schedule-end-date').value = formatDateForInput(endDate);
    
    // Reset branch and room selection to placeholder
    const branchSelect = document.getElementById('schedule-branch');
    if (branchSelect) {
      branchSelect.value = '';
      selectedBranchId = null;
    }
    
    // Reset room dropdown (will only show placeholder)
    loadRoomsForBranch(null);
    
    // Update modal title
    document.getElementById('schedule-modal-title').innerHTML = '<i class="fas fa-sync mr-2"></i> Create Recurring Schedule';
    
    // Show recurring options
    recurringOptions.classList.remove('hidden');
    endDateContainer.classList.remove('hidden');
    isRecurring = true;
    
    // Show the modal
    scheduleModal.classList.remove('hidden');
  }
  
  // Handle form submission
  async function handleFormSubmit(e) {
    e.preventDefault();
    
    // Get required fields
    const teacherId = document.getElementById('schedule-teacher').value;
    const branchId = document.getElementById('schedule-branch').value;
    const roomId = document.getElementById('schedule-room').value;
    
    // Validate selections
    if (!teacherId) {
      showToast('Please select a teacher', 'error');
      return;
    }
    
    if (!branchId) {
      showToast('Please select a branch', 'error');
      return;
    }
    
    if (!roomId) {
      showToast('Please select a room', 'error');
      return;
    }
    
    try {
      const formData = new FormData(scheduleForm);
      const scheduleData = {
        title: formData.get('title'),
        teacher_id: parseInt(formData.get('teacher_id')),
        room_id: parseInt(formData.get('room_id')),
        start_time: formData.get('start_time'),
        end_time: formData.get('end_time'),
        description: formData.get('description') || '',
        created_by: 1 // Assuming admin user ID 1 - adjust as needed
      };
      
      if (isRecurring) {
        // Handle recurring schedule
        scheduleData.start_date = formData.get('schedule_date');
        scheduleData.end_date = formData.get('end_date');
        
        // Add recurring days
        scheduleData.monday = formData.get('monday') === 'true';
        scheduleData.tuesday = formData.get('tuesday') === 'true';
        scheduleData.wednesday = formData.get('wednesday') === 'true';
        scheduleData.thursday = formData.get('thursday') === 'true';
        scheduleData.friday = formData.get('friday') === 'true';
        scheduleData.saturday = formData.get('saturday') === 'true';
        scheduleData.sunday = formData.get('sunday') === 'true';
        
        const res = await Post('/admin/schedules/recurring/create', scheduleData);
        if (res.success) {
          showToast(`Created ${res.count} recurring schedules`, 'success');
          closeScheduleModal();
          refreshCalendar();
        } else {
          showToast(res.message || 'Failed to create recurring schedules', 'error');
        }
      } else if (selectedEvent) {
        // Handle update
        const scheduleId = document.getElementById('schedule-id').value;
        scheduleData.schedule_date = formData.get('schedule_date');
        
        const res = await Put(`/admin/schedules/update/${scheduleId}`, scheduleData);
        if (res.success) {
          showToast('Schedule updated successfully', 'success');
          closeScheduleModal();
          refreshCalendar();
        } else {
          showToast(res.message || 'Failed to update schedule', 'error');
        }
      } else {
        // Handle single schedule creation
        scheduleData.schedule_date = formData.get('schedule_date');
        
        const res = await Post('/admin/schedules/create', scheduleData);
        if (res.success) {
          showToast('Schedule created successfully', 'success');
          closeScheduleModal();
          refreshCalendar();
        } else {
          showToast(res.message || 'Failed to create schedule', 'error');
        }
      }
    } catch (error) {
      console.error("Error saving schedule:", error);
      showToast("Failed to save schedule", "error");
    }
  }
  
  // Open delete confirmation modal
  function openDeleteModal() {
    if (!selectedEvent) return;
    
    // Check if event is part of recurring series
    const isRecurring = selectedEvent.extendedProps.recurrenceId ? true : false;
    
    // Update the delete modal content
    const deleteModalTitle = document.querySelector('#delete-schedule-modal h2');
    if (deleteModalTitle) {
      deleteModalTitle.textContent = 'Confirm Delete - ' + selectedEvent.title;
    }
    
    const deleteModalMessage = document.querySelector('#delete-schedule-modal p');
    if (deleteModalMessage) {
      deleteModalMessage.textContent = isRecurring 
        ? 'This is part of a recurring schedule. What would you like to delete?' 
        : 'Are you sure you want to delete this schedule?';
    }
    
    // Show/hide recurring options
    const recurringDeleteOptions = document.getElementById('recurring-delete-options');
    if (recurringDeleteOptions) {
      if (isRecurring) {
        recurringDeleteOptions.classList.remove('hidden');
        
        // Default to "this event only"
        const singleOption = document.querySelector('input[name="delete-option"][value="single"]');
        if (singleOption) singleOption.checked = true;
      } else {
        recurringDeleteOptions.classList.add('hidden');
      }
    }
    
    // Show the delete confirmation modal
    const deleteModal = document.getElementById('delete-schedule-modal');
    if (deleteModal) {
      deleteModal.classList.remove('hidden');
    } else {
      console.error("Delete modal element not found!");
    }
  }
  
  // Handle delete confirmation
  async function handleDeleteConfirm() {
    if (!selectedEvent) return;
    
    try {
      const scheduleId = selectedEvent.id;
      let queryParams = '';
      
      // Handle recurring delete options
      if (selectedEvent.extendedProps.recurrenceId) {
        const deleteOption = document.querySelector('input[name="delete-option"]:checked');
        if (deleteOption) {
          const deleteValue = deleteOption.value;
          if (deleteValue === 'all') {
            queryParams = '?all=true';
          } else if (deleteValue === 'future') {
            queryParams = '?future=true';
          }
        }
      }
      
      const res = await Delete(`/admin/schedules/delete/${scheduleId}${queryParams}`);
      if (res.success) {
        showToast(res.message || 'Schedule deleted successfully', 'success');
        closeDeleteModal();
        refreshCalendar();
      } else {
        showToast(res.message || 'Failed to delete schedule', 'error');
      }
    } catch (error) {
      console.error("Error deleting schedule:", error);
      showToast("Failed to delete schedule", "error");
    }
  }
  
  // Close schedule modal
  function closeScheduleModal() {
    scheduleModal.classList.add('hidden');
    scheduleForm.reset();
    selectedEvent = null;
  }
  
  // Close delete modal
  function closeDeleteModal() {
    const deleteModal = document.getElementById('delete-schedule-modal');
    if (deleteModal) {
      deleteModal.classList.add('hidden');
    }
  }
  
  // Refresh calendar events
  function refreshCalendar() {
    calendar.refetchEvents();
  }
  
  // Apply filters to calendar
  function applyFilters() {
    const teacherId = document.getElementById('teacher-filter').value;
    const roomId = document.getElementById('room-filter').value;
    const branchId = document.getElementById('schedule-branch-filter').value; // CHANGED ID HERE
    
    calendar.getEvents().forEach(event => {
      let visible = true;
      
      if (teacherId !== 'all' && event.extendedProps.teacherId != teacherId) {
        visible = false;
      }
      
      if (roomId !== 'all' && event.extendedProps.roomId != roomId) {
        visible = false;
      }
      
      // Add branch filtering
      if (branchId !== 'all') {
        // Find room to check its branch
        const room = rooms.find(r => r.id == event.extendedProps.roomId);
        if (!room || room.branch_id != branchId) {
          visible = false;
        }
      }
      
      if (visible) {
        event.setProp('display', 'auto');
      } else {
        event.setProp('display', 'none');
      }
    });
  }
  
  // Format date for input fields (YYYY-MM-DD)
  function formatDateForInput(date) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  }
  
  // Format time for input fields (HH:MM)
  function formatTimeForInput(date) {
    const hours = String(date.getHours()).padStart(2, '0');
    const minutes = String(date.getMinutes()).padStart(2, '0');
    return `${hours}:${minutes}`;
  }
  
  // Set up event listeners
  function setupEventListeners() {
    createScheduleBtn.addEventListener('click', () => openCreateModal());
    createRecurringBtn.addEventListener('click', openRecurringModal);
    closeScheduleModalBtn.addEventListener('click', closeScheduleModal);
    scheduleForm.addEventListener('submit', handleFormSubmit);
    
    // Add branch change handler
    handleBranchChange();
    
    // Branch filter change
    const branchFilter = document.getElementById('schedule-branch-filter'); // CHANGED ID HERE
    if (branchFilter) {
      branchFilter.addEventListener('change', function() {
        // When branch filter changes, update room filter options
        const roomFilter = document.getElementById('room-filter');
        if (roomFilter) {
          const selectedBranchId = this.value;
          
          // Clear room filter options
          roomFilter.innerHTML = '<option value="all">All Rooms</option>';
          
          // Add filtered room options
          if (selectedBranchId === 'all') {
            rooms.forEach(room => {
              const option = new Option(room.room_name, room.id);
              roomFilter.appendChild(option);
            });
          } else {
            const filteredRooms = rooms.filter(room => room.branch_id == selectedBranchId);
            filteredRooms.forEach(room => {
              const option = new Option(room.room_name, room.id);
              roomFilter.appendChild(option);
            });
          }
        }
      });
    }
    
    // Delete modal
    document.getElementById('schedule-form').addEventListener('keydown', e => {
      if (selectedEvent && e.key === 'Delete' && e.ctrlKey) {
        e.preventDefault();
        openDeleteModal();
      }
    });
    
    cancelScheduleDeleteBtn.addEventListener('click', closeDeleteModal);
    confirmScheduleDeleteBtn.addEventListener('click', handleDeleteConfirm);
    
    // Filters
    document.getElementById('apply-filters-btn').addEventListener('click', applyFilters);
    
    // Close modals on outside click
    scheduleModal.addEventListener('click', e => {
      if (e.target === scheduleModal) closeScheduleModal();
    });
    
    deleteModal.addEventListener('click', e => {
      if (e.target === deleteModal) closeDeleteModal();
    });
  }
  
  // Initialize everything
  function initialize() {
    initializeCalendar();
    
    // Load data in sequence with promises to ensure correct order
    loadBranches()
      .then(() => loadTeachers())
      .then(() => loadRooms())
      .then(() => setupEventListeners());
    
    // Handle ESC key to close modals
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape') {
        if (!scheduleModal.classList.contains('hidden')) {
          closeScheduleModal();
        }
        if (!deleteModal.classList.contains('hidden')) {
          closeDeleteModal();
        }
      }
    });
  }
  
  // Initialize when tab is activated
  const scheduleTab = document.querySelector('button[data-target="schedule-management"]');
  if (scheduleTab) {
    scheduleTab.addEventListener('click', () => {
      // Small timeout to ensure the section is visible when initializing
      setTimeout(() => {
        if (calendar) {
          calendar.updateSize();
        } else {
          initialize();
        }
      }, 100);
    });
  } else {
    // If no tab system, initialize directly
    initialize();
  }
  
  // Add this function - it's referenced but not defined in your code
  function handleBranchChange() {
    const branchSelect = document.getElementById('schedule-branch');
    if (branchSelect) {
      branchSelect.addEventListener('change', function() {
        selectedBranchId = this.value;
        loadRoomsForBranch(selectedBranchId);
      });
    }
  }
  
  // Add this new function to specifically load rooms for a branch in the form
  function loadRoomsForBranch(branchId) {
    const roomSelect = document.getElementById('schedule-room');
    if (!roomSelect) return;
    
    // Clear existing options with placeholder
    roomSelect.innerHTML = '<option value="">Select a room...</option>';
    
    if (!branchId) {
      // If no branch selected, just show the placeholder
      return;
    }
    
    // Get rooms for this branch
    const branchRooms = rooms.filter(room => room.branch_id == branchId && room.status === 'active');
    
    // Add room options
    if (branchRooms.length > 0) {
      branchRooms.forEach(room => {
        const option = document.createElement('option');
        option.value = room.id;
        option.textContent = room.room_name;
        roomSelect.appendChild(option);
      });
    } else {
      // If no rooms in this branch
      const option = document.createElement('option');
      option.value = '';
      option.textContent = 'No rooms available';
      option.disabled = true;
      roomSelect.appendChild(option);
    }
  }
});