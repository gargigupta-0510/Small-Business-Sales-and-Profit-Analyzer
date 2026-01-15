const express = require("express");
const jwt = require("jsonwebtoken");
const bodyParser = require("body-parser");
const fs = require("fs");
const cors = require("cors");
const path = require("path");                        //added
require("dotenv").config();

const app = express();
app.use(bodyParser.json());
app.use(cors());

app.use(express.static(path.join(__dirname, "../frontend")));   //added

const USERS_FILE = "users.json";
const SECRET_KEY = process.env.JWT_SECRET;




function verifyToken(req, res, next) {
    const token = req.headers.authorization;

    if (!token) {
        return res.status(401).json({ message: "No token provided" });
    }

    try {
        const decoded = jwt.verify(token, "SECRET_KEY");
        req.user = decoded; // attach user to request
        next();
    } catch (err) {
        return res.status(401).json({ message: "Invalid token" });
    }
}


/* ---------- Load Users ---------- */
function loadUsers() {
  if (!fs.existsSync(USERS_FILE)) return [];
  return JSON.parse(fs.readFileSync(USERS_FILE));
}

/* ---------- Save Users ---------- */
function saveUsers(users) {
  fs.writeFileSync(USERS_FILE, JSON.stringify(users, null, 2));
}

/* ---------- Register ---------- */
app.post("/register", (req, res) => {
  const { username, password, role, business, businessName, businessAddress } = req.body;
  const users = loadUsers();

  if (users.find(u => u.username === username)) {
    return res.status(400).json({ message: "User already exists" });
  }

 
  users.push({ username, password, role, business, businessName, businessAddress });
  saveUsers(users);

  res.json({ message: "Registration successful" });
});

/* ---------- Login ---------- */
app.post("/login", (req, res) => {
  const { username, password } = req.body;
  const users = loadUsers();

  const user = users.find(
    u => u.username === username && u.password === password
  );

  if (!user) {
    return res.status(401).json({ message: "Invalid credentials" });
  }

  const token = jwt.sign(
    {
      username: user.username,
      role: user.role,
      business: user.business,
      businessName: user.businessName,
      businessAddress: user.businessAddress
    },
    SECRET_KEY,
    { expiresIn: "1h" }
  );

  res.json({ token });
});


/* ---------- update profile ---------- */
app.post("/update-profile", verifyToken, (req, res) => {
    const { businessName, businessAddress } = req.body;
    const username = req.user.username; // decoded from JWT

    const fs = require("fs");
    const path = require("path");

    const usersFile = path.join(__dirname, "users.json");
    const users = JSON.parse(fs.readFileSync(usersFile, "utf-8"));

    const userIndex = users.findIndex(u => u.username === username);

    if (userIndex === -1) {
        return res.status(404).json({ message: "User not found" });
    }

    users[userIndex].businessName = businessName;
    users[userIndex].businessAddress = businessAddress;

    fs.writeFileSync(usersFile, JSON.stringify(users, null, 2));

    res.json({ message: "Profile updated successfully" });
});



/* ---------- Role Verification ---------- */
function verifyRole(role) {
  return (req, res, next) => {
    const token = req.headers["authorization"];
    if (!token) return res.sendStatus(403);

    jwt.verify(token, SECRET_KEY, (err, user) => {
      if (err || user.role !== role) return res.sendStatus(403);
      req.user = user;
      next();
    });
  };
}

/* ---------- Protected Route ---------- */
app.get("/owner", verifyRole("Owner"), (req, res) => {
  res.json({ message: "Owner dashboard access granted" });
});

app.get("/accountant", verifyRole("Owner", "Accountant"), (req, res) => {
  res.json({ message: "Accountant access granted" });
});

app.get("/staff", verifyRole("Owner", "Accountant", "Staff"), (req, res) => {
  res.json({ message: "Staff access granted" });
});

app.get("/", (req, res) => {
  res.sendFile(path.join(__dirname, "../backend/login.html"));
});

app.listen(3000, () =>
  console.log("Server running at http://localhost:3000")
);
