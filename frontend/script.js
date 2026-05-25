// Changement stratégique sur localhost pour éviter les blocages de certains navigateurs
const API_URL = "http://localhost:8000/api";
let sessionUser = localStorage.getItem("sessionUser") || null;
let sessionRole = localStorage.getItem("sessionRole") || null;
let sessionFullName = localStorage.getItem("sessionFullName") || null;

document.addEventListener("DOMContentLoaded", () => {
    if (sessionUser && sessionRole && sessionUser !== "null" && sessionRole !== "null") {
        restoreSession(sessionRole, sessionUser, sessionFullName);
    }
});

function toggleAuthViews(showRegister) {
    if (showRegister) {
        document.getElementById('loginView').classList.add('d-none');
        document.getElementById('registerView').classList.remove('d-none');
    } else {
        document.getElementById('registerView').classList.add('d-none');
        document.getElementById('loginView').classList.remove('d-none');
    }
}

async function handleRegister(event) {
    if (event) event.preventDefault();

    const fullName = document.getElementById('regFullName').value;
    const username = document.getElementById('regUser').value;
    const password = document.getElementById('regPass').value;

    if (!fullName || !username || !password) return alert("Veuillez remplir tous les champs.");

    try {
        const response = await fetch(`${API_URL}/register`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, password, full_name: fullName })
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "Échec de l'enregistrement");
        }

        alert("Compte créé ! Veuillez vous connecter.");
        document.getElementById('regFullName').value = "";
        document.getElementById('regUser').value = "";
        document.getElementById('regPass').value = "";
        toggleAuthViews(false);
    } catch (error) { alert(error.message); }
}

async function handleLogin(event) {
    if (event) event.preventDefault();

    const userIn = document.getElementById('loginUser').value.trim();
    const passIn = document.getElementById('loginPass').value;

    if (!userIn || !passIn) return alert("Champs obligatoires.");

    try {
        console.log("Tentative de connexion pour :", userIn);
        const response = await fetch(`${API_URL}/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username: userIn, password: passIn })
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "Identifiants invalides");
        }

        const data = await response.json();
        console.log("Connexion réussie ! Données du serveur :", data);
        
        localStorage.setItem("sessionUser", data.username);
        localStorage.setItem("sessionRole", data.role);
        localStorage.setItem("sessionFullName", data.full_name);
        
        restoreSession(data.role, data.username, data.full_name);
    } catch (error) { 
        console.error("Erreur attrapée lors du login:", error);
        alert(error.message || "Impossible de joindre le serveur."); 
    }
}

function restoreSession(role, username, fullName) {
    sessionUser = username;
    sessionRole = role;
    sessionFullName = fullName;

    document.getElementById('authContainer').classList.add('d-none');
    const nav = document.getElementById('mainNav');
    nav.classList.remove('d-none');
    nav.classList.add('d-flex');
    
    document.getElementById('userBadge').innerText = `${fullName} (${role})`;

    const normalizedRole = role.toLowerCase().trim();

    // Vérification souple insensible aux majuscules/accents
    if (normalizedRole.includes("admin")) {
        console.log("Ouverture : Espace Administrateur");
        document.getElementById('adminView').classList.remove('d-none');
        document.getElementById('doctorView').classList.add('d-none');
        loadAdminDashboard();
    } else {
        console.log("Ouverture : Espace Docteur");
        document.getElementById('doctorView').classList.remove('d-none');
        document.getElementById('adminView').classList.add('d-none');
        loadUserHistory();
    }
}

function logout() {
    localStorage.clear();
    location.reload();
}

function previewFile() {
    const file = document.getElementById('imageSelect').files[0];
    const preview = document.getElementById('imagePreview');
    const windowFrame = document.getElementById('scanWindow');
    const drop = document.getElementById('dropZone');
    
    if (file) {
        const reader = new FileReader();
        reader.onload = (e) => {
            preview.src = e.target.result;
            windowFrame.style.display = "block";
            drop.style.display = "none";
        };
        reader.readAsDataURL(file);
    }
}

async function startScan(event) {
    if (event) event.preventDefault();

    const fileInput = document.getElementById('imageSelect');
    if (!fileInput.files[0]) return alert("Fichier manquant.");

    const windowFrame = document.getElementById('scanWindow');
    const results = document.getElementById('resultsArea');
    windowFrame.classList.add('scanning');

    const formData = new FormData();
    formData.append("username", sessionUser);
    formData.append("file", fileInput.files[0]);

    try {
        const response = await fetch(`${API_URL}/predict`, { method: "POST", body: formData });
        
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "Erreur lors de la prédiction");
        }

        const data = await response.json();

        document.getElementById('resStatus').innerText = data.prediction;
        document.getElementById('resConf').innerText = data.confidence;
        document.getElementById('resStatus').className = (data.prediction === "Sain") ? "fw-bold text-success" : "fw-bold text-danger";

        setTimeout(() => {
            results.classList.remove('d-none');
            windowFrame.classList.remove('scanning');
            loadUserHistory();
        }, 1200);
    } catch (e) {
        windowFrame.classList.remove('scanning');
        alert(e.message || "Erreur serveur.");
    }
}

async function loadUserHistory() {
    try {
        const response = await fetch(`${API_URL}/history?username=${sessionUser}`);
        const logs = await response.json();
        const tbody = document.getElementById('userHistoryTable');
        
        tbody.innerHTML = logs.map(log => {
            let badgeClass = "bg-warning";
            if (log.status === "Validé") badgeClass = "bg-success";
            if (log.status === "Rejeté") badgeClass = "bg-danger";
            
            return `<tr>
                <td>${log.timestamp}</td>
                <td class="${log.prediction === 'Sain' ? 'text-success' : 'text-danger'} fw-bold">${log.prediction}</td>
                <td class="text-primary">${log.confidence}</td>
                <td><span class="badge ${badgeClass}">${log.status}</span></td>
            </tr>`;
        }).join('');
    } catch (e) { console.error(e); }
}

async function loadAdminDashboard() {
    try {
        const responseLogs = await fetch(`${API_URL}/admin/logs`);
        const data = await responseLogs.json();
        
        document.getElementById('statTotal').innerText = data.stats.total;
        document.getElementById('statPositives').innerText = data.stats.pos_ratio + "%";
        document.getElementById('statPending').innerText = data.stats.pending;

        const tbodyLogs = document.getElementById('adminAuditLogTable');
        tbodyLogs.innerHTML = data.logs.map(log => `
            <tr>
                <td class="text-info">${log.timestamp}</td>
                <td><span class="badge bg-secondary">${log.username}</span></td>
                <td class="${log.prediction === 'Sain' ? 'text-success' : 'text-danger'} fw-bold">${log.prediction}</td>
                <td class="text-primary">${log.confidence}</td>
                <td><span class="badge ${log.status === 'Validé' ? 'bg-success' : log.status === 'Rejeté' ? 'bg-danger' : 'bg-warning'}">${log.status}</span></td>
                <td class="text-end">
                    ${log.status === 'En attente de validation' ? `
                        <button class="btn btn-xs btn-success me-1 py-1 px-2 small" style="font-size:11px;" onclick="updateStatus(${log.id}, 'Validé')">Valider</button>
                        <button class="btn btn-xs btn-danger py-1 px-2 small" style="font-size:11px;" onclick="updateStatus(${log.id}, 'Rejeté')">Rejeter</button>
                    ` : `<span class="text-muted small italic">Archivé</span>`}
                </td>
            </tr>
        `).join('');

        const responseUsers = await fetch(`${API_URL}/admin/users`);
        const users = await responseUsers.json();
        const tbodyUsers = document.getElementById('adminUsersTable');
        
        if(users.length === 0) {
            tbodyUsers.innerHTML = `<tr><td colspan="2" class="text-center text-muted py-3">Aucun médecin inscrit</td></tr>`;
            return;
        }

        tbodyUsers.innerHTML = users.map(user => `
            <tr>
                <td>
                    <div class="fw-bold">${user.full_name}</div>
                    <small class="text-muted">@${user.username}</small>
                </td>
                <td class="text-end">
                    <button class="btn btn-sm btn-outline-danger py-1 px-2" style="font-size:11px;" onclick="deleteUser(${user.id}, '${user.full_name}')">Supprimer</button>
                </td>
            </tr>
        `).join('');

    } catch (e) { console.error("Erreur de chargement du dashboard admin", e); }
}

async function deleteUser(userId, fullName) {
    if (!confirm(`Voulez-vous vraiment supprimer le compte de ${fullName} ?`)) return;

    try {
        const response = await fetch(`${API_URL}/admin/users/${userId}`, { method: "DELETE" });
        if (response.ok) {
            alert("Utilisateur supprimé avec succès.");
            loadAdminDashboard();
        } else {
            alert("Erreur lors de la suppression.");
        }
    } catch (e) { console.error(e); }
}

async function updateStatus(logId, newStatus) {
    try {
        await fetch(`${API_URL}/admin/validate`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ log_id: logId, status: newStatus })
        });
        loadAdminDashboard();
    } catch (e) { alert("Échec de la mise à jour."); }
}