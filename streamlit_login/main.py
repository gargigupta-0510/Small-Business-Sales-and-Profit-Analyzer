import streamlit as st
import requests
import jwt
from dashboard.accountant import show_accountant
from dashboard.owner import show_owner
from dashboard.staff import show_staff
import base64




#----------Tab name and icon----------
st.set_page_config(
    page_title="RetailRadar",
    layout="centered"
)


#----------Button Hover Effect----------
st.markdown("""
<style>
div.stButton > button {
    background-color: #5c6c85;
    color: white;
    border-radius: 8px;
    height: 45px;
    width: 100%;
    font-weight: bold;
    transition: 0.3s;
}

div.stButton > button:hover {
    background-color: dark green;
    color: white;
    transform: scale(1.05);
}
</style>
""", unsafe_allow_html=True)



st.markdown("""
<style>

/* Target dataframe container */
div[data-testid="stDataFrame"] div[role="grid"] {
    color: black;
}

/* Header cells */
div[data-testid="stDataFrame"] div[role="columnheader"] {
    background-color: #1f4e79 !important;
    color: white !important;
    font-weight: bold;
}

/* Row hover */
div[data-testid="stDataFrame"] div[role="row"]:hover {
    background-color: #d6eaff !important;
}

</style>
""", unsafe_allow_html=True)



# ---------- Session State -----------
if "page" not in st.session_state: 
    st.session_state.page="login"               #default page as login page

if "user" not in st.session_state:
    st.session_state.user = {}

if "jwt" not in st.session_state:
    st.session_state.jwt = None


#st.write("Current page:", st.session_state.page)

#-------Heading of login/register page---------
if st.session_state.page in ["login", "register"]:
    st.markdown("<h1 style='text-align:center;'>📊 RetailRadar</h1>", unsafe_allow_html=True)
    st.markdown("<h4 style='text-align:center;'>An AI-Driven Sales, Inventory and Profit Intelligence Platform for Small Grocery Retailers</h4>", unsafe_allow_html=True)
    #st.markdown("<h3 style='text-align:center;'>Login to access your dashboard</h3>", unsafe_allow_html=True)
    st.divider()

#st.markdown("## Welcome Back!!")
#st.markdown("### 🔐 Login to your account")



# ---------- Login page ----------

if st.session_state.page == "login" and not st.session_state.jwt:

    def set_bg_local(image_file):
        with open(image_file, "rb") as f:
            data = base64.b64encode(f.read()).decode()

        st.markdown(
            f"""
            <style>
            .stApp {{
                background-image: url("data:image/jpg;base64,{data}");
                background-size: cover;
            }}
            </style>
            """,
            unsafe_allow_html=True
        )

    set_bg_local("assets/grocery1.jpg")


    st.markdown("## Welcome Back!!")
    st.markdown("### 🔐 Login to your account")
    username = st.text_input("Username", key="login_username")
    password = st.text_input("Password", type="password", key="login_password")

    if st.button("Login", type="primary"):
        if not username or not password:
            st.warning("Please fill all fields")
        else:
            res = requests.post(
               "http://localhost:3000/login",
                json={"username": username, "password": password}
            )

            if res.status_code == 200:
                st.session_state.jwt = res.json()["token"]
                st.success("Login successful!")

                #fetching details after login
                decoded = jwt.decode(
                    st.session_state.jwt,
                    options={"verify_signature": False}
                )

                st.session_state.user = {
                    "username": decoded["username"],
                    "role": decoded["role"],
                    "business": decoded["business"],
                    "businessName": decoded["businessName"],
                    "businessAddress": decoded["businessAddress"]
                }
                st.session_state.page = "dashboard"
                st.rerun()
            
                
            else:
                st.error("Invalid credentials!")

    st.divider()
    st.write("Don't have an account?")
    if st.button("Create Account", type="primary"):
        st.session_state.page = "register"
        st.rerun()
                

        
    
#---------register page----------

elif st.session_state.page == "register":

    def set_bg_local(image_file):
        with open(image_file, "rb") as f:
            data = base64.b64encode(f.read()).decode()

        st.markdown(
            f"""
            <style>
            .stApp {{
                background-image: url("data:image/jpg;base64,{data}");
                background-size: cover;
            }}
            </style>
            """,
            unsafe_allow_html=True
        )

    set_bg_local("assets/grocery1.jpg")


    st.subheader("Register new account")
    new_username=st.text_input("Username")
    new_password=st.text_input("Password", type="password")
    role=st.selectbox("Select Role", ["Owner", "Accountant", "Staff"])
    business=st.selectbox("Business Type", ["Retailer", "Wholesaler"])
    st.subheader("Business Profile Details")
    business_name=st.text_input("Business Name")
    business_address=st.text_input("Business Address")


    if st.button("Register", type="primary"):
        if not new_username or not new_password or not role or not business or not business_name or not business_address:
            st.warning("Please fill all fields")

        else:
            res = requests.post(
                "http://localhost:3000/register",
                json={
                    "username": new_username,
                    "password": new_password,
                    "role": role,
                    "business": business,   
                    "businessName": business_name,
                    "businessAddress": business_address
                    
                }
            )

            if res.status_code == 200:
                st.success("Registration successful! Please login.")
                st.session_state.login_username = ""
                st.session_state.login_password = ""

                
            else:
                st.error("User already exists.")
        
    st.divider()
    if st.button("Back to Login"):
        st.session_state.page = "login"
        st.rerun()


#----------Dashboard page----------
elif st.session_state.page == "dashboard":

    role = st.session_state.user["role"]
    business = st.session_state.user["business"]
    business_name = st.session_state.user["businessName"]

    st.title(f"{role}'s Dashboard")
    st.subheader(f"🏢 {business_name}")
    st.divider()

    with st.sidebar:
        st.header("👤 Profile")

        st.write(f"**{role} Name:** {st.session_state.user['username']}")
        st.write(f"**Business Type:** {st.session_state.user['business']}")

        # Editable only for Owner
        if st.session_state.user["role"] == "Owner":
            business_name = st.text_input(
                "Business Name",
                st.session_state.user["businessName"]
            )
            business_address = st.text_area(
                "Business Address",
                st.session_state.user["businessAddress"]
            )

            if st.button("💾 Update Profile"):
                # update frontend state
                st.session_state.user["businessName"] = business_name
                st.session_state.user["businessAddress"] = business_address

                #update profile in backend 
                requests.post(
                    "http://localhost:3000/update-profile",
                    headers={
                        "Authorization": st.session_state.jwt
                    },
                    json={
                        "businessName": business_name,
                        "businessAddress": business_address
                    }
                )

                st.success("Profile updated successfully")

        else:
            # Read-only view for Accountant & Staff
            st.write(f"**Business Name:** {st.session_state.user['businessName']}")
            st.write(f"**Business Address:** {st.session_state.user['businessAddress']}")

        st.divider()

        



    if role == "Accountant":
        show_accountant(business_name, business)

    elif role == "Owner":
        show_owner(business_name, business)

    elif role == "Staff":
        show_staff(business_name, business)


    
    

