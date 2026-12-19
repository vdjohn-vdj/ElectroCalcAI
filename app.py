import math
import json
import uuid
from pathlib import Path
from datetime import datetime

import streamlit as st
import calculators
import ai_engine
import pdf_reports




# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="ElectroCalc AI - Electrical & Electronics Engineering Calculator",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# 2. PERMANENT CHAT STORAGE
# ==========================================

CHAT_FILE = Path(__file__).resolve().parent / "chat_history.json"


def current_timestamp():
    return datetime.now().strftime("%d %b %Y, %I:%M %p")


def load_chats():
    """Load saved conversations from JSON."""

    try:
        if CHAT_FILE.exists():
            with open(CHAT_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)

                if isinstance(data, dict):
                    return data

    except (json.JSONDecodeError, OSError):
        st.warning("Could not load saved chat history.")

    return {}


def write_chats():
    """Save all conversations safely."""

    try:
        temp_file = CHAT_FILE.with_suffix(".tmp")

        with open(temp_file, "w", encoding="utf-8") as file:
            json.dump(
                st.session_state.saved_chats,
                file,
                indent=4,
                ensure_ascii=False
            )

        temp_file.replace(CHAT_FILE)

    except OSError:
        st.error("Unable to save chat history.")


def create_new_chat():
    """Create a new conversation."""

    chat_id = str(uuid.uuid4())

    st.session_state.saved_chats[chat_id] = {
        "title": "New Chat",
        "messages": [],
        "created_at": current_timestamp(),
        "updated_at": current_timestamp()
    }

    st.session_state.current_chat_id = chat_id
    st.session_state.chat_history = []

    write_chats()


def save_current_chat():
    """Save current conversation."""

    chat_id = st.session_state.current_chat_id

    if not chat_id:
        return

    if chat_id not in st.session_state.saved_chats:
        st.session_state.saved_chats[chat_id] = {
            "title": "New Chat",
            "messages": [],
            "created_at": current_timestamp(),
            "updated_at": current_timestamp()
        }

    messages = st.session_state.chat_history

    st.session_state.saved_chats[chat_id]["messages"] = messages
    st.session_state.saved_chats[chat_id]["updated_at"] = (
        current_timestamp()
    )

    # Automatically create a title from the first question.
    if messages:
        first_question = next(
            (
                message["content"]
                for message in messages
                if message["role"] == "user"
            ),
            "New Chat"
        )

        title = first_question.strip().replace("\n", " ")

        st.session_state.saved_chats[chat_id]["title"] = (
            title[:40] + "..." if len(title) > 40 else title
        )

    write_chats()


def open_chat(chat_id):
    """Open an existing conversation."""

    if chat_id in st.session_state.saved_chats:

        st.session_state.current_chat_id = chat_id

        st.session_state.chat_history = (
            st.session_state.saved_chats[chat_id]["messages"].copy()
        )


def delete_chat(chat_id):
    """Delete an individual conversation."""

    if chat_id in st.session_state.saved_chats:

        del st.session_state.saved_chats[chat_id]

        if st.session_state.current_chat_id == chat_id:
            st.session_state.current_chat_id = None
            st.session_state.chat_history = []

        write_chats()


def clear_all_chats():
    """Delete all conversations."""

    st.session_state.saved_chats = {}
    st.session_state.current_chat_id = None
    st.session_state.chat_history = []

    write_chats()


# ==========================================
# 3. SESSION STATE
# ==========================================

defaults = {
    "calculation_history": [],
    "chat_history": [],
    "theme_mode": "Light",
    "global_selected_tool": "Dashboard",
    "sidebar_tool_selection": "Dashboard",
    "ai_tutor_mode": "General Learning",
    "current_chat_id": None,
    "confirm_clear_chats": False,
    "generated_pdf_reports": {}
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# Load saved chats only once per session.
if "chat_storage_initialized" not in st.session_state:

    st.session_state.saved_chats = load_chats()

    st.session_state.chat_storage_initialized = True

    # Restore the most recently updated conversation.
    if st.session_state.saved_chats:

        latest_chat = max(
            st.session_state.saved_chats,
            key=lambda chat_id: st.session_state.saved_chats[
                chat_id
            ].get("updated_at", "")
        )

        open_chat(latest_chat)

    else:
        create_new_chat()

elif "saved_chats" not in st.session_state:

    st.session_state.saved_chats = load_chats()


def record_calculation(name, result):

    st.session_state.calculation_history.insert(
        0,
        {
            "name": name,
            "result": str(result)
        }
    )

    st.session_state.calculation_history = (
        st.session_state.calculation_history[:30]
    )

    try:
        pdf_bytes = pdf_reports.generate_calculation_pdf(
            title=name,
            given_values={
                "Calculation": name
            },
            formula="Refer to the calculation steps",
            steps=[
                "Calculation completed successfully.",
                f"Result: {result}"
            ],
            result=str(result)
        )

        st.session_state.generated_pdf_reports[name] = pdf_bytes

    except Exception as error:
        st.error(f"PDF generation failed: {error}")


# ==========================================
# 4. TOOL DATABASE
# ==========================================

tools = [
    "Dashboard",
    "Ohm's Law",
    "Voltage Divider",
    "Power",
    "Series Resistance",
    "Parallel Resistance",
    "Frequency",
    "Capacitor Charge",
    "Capacitor Energy",
    "Inductor Energy",
    "Inductive Reactance",
    "Capacitive Reactance",
    "Resonant Frequency",
    "Formula Library",
    "Circuit Learning",
    "Series Circuit Simulator",
    "Parallel Circuit Simulator",
    "RC Circuit Simulator",
    "RLC Circuit Simulator",
    "AI Tutor"
]


search_database = {

    "Dashboard": ["home", "main page"],

    "Ohm's Law": [
        "voltage", "current", "resistance", "VIR"
    ],

    "Voltage Divider": [
        "output voltage", "resistors"
    ],

    "Power": [
        "watt", "electrical power"
    ],

    "Series Resistance": [
        "series circuit", "resistors"
    ],

    "Parallel Resistance": [
        "parallel circuit", "resistors"
    ],

    "Frequency": [
        "time period", "hertz"
    ],

    "Capacitor Charge": [
        "charge", "capacitance"
    ],

    "Capacitor Energy": [
        "energy", "capacitor"
    ],

    "Inductor Energy": [
        "energy", "inductor"
    ],

    "Inductive Reactance": [
        "XL", "inductor", "reactance"
    ],

    "Capacitive Reactance": [
        "XC", "capacitor", "reactance"
    ],

    "Resonant Frequency": [
        "resonance", "RLC"
    ],

    "Formula Library": [
        "analog electronics",
        "digital electronics",
        "electrical machines",
        "network theory",
        "KCL", "KVL", "BJT",
        "MOSFET", "flip flop",
        "transformer", "DC motor",
        "oscillator"
    ],

    "Circuit Learning": [
        "series circuit",
        "parallel circuit",
        "RC circuit",
        "RLC circuit"
    ],

    "Series Circuit Simulator": [
        "series simulation"
    ],

    "Parallel Circuit Simulator": [
        "parallel simulation"
    ],

    "RC Circuit Simulator": [
        "capacitor charging",
        "discharging"
    ],

    "RLC Circuit Simulator": [
        "impedance", "resonance", "reactance"
    ],

    "AI Tutor": [
        "artificial intelligence",
        "engineering questions"
    ]
}


# ==========================================
# 5. THEME SETTINGS
# ==========================================

dark_mode = st.session_state.theme_mode == "Dark"

if dark_mode:

    background = "#130d20"
    sidebar_background = "#1c1430"
    card_background = "#291d40"
    text_color = "#f5efff"
    muted_color = "#c4b5d9"
    border_color = "#493463"
    accent_color = "#c29aff"
    input_background = "#332447"

else:

    background = "#f8f5ff"
    sidebar_background = "#f0eaff"
    card_background = "#ffffff"
    text_color = "#24143d"
    muted_color = "#75658f"
    border_color = "#e2d5ff"
    accent_color = "#673ab7"
    input_background = "#ffffff"


# ==========================================
# 6. PURPLE GRADIENT CSS
# ==========================================

st.markdown(f"""
<style>

.stApp {{
    background: {background};
    color: {text_color};
}}

[data-testid="stHeader"] {{
    background: transparent;
}}

[data-testid="stSidebar"] {{
    background: {sidebar_background};
    border-right: 1px solid {border_color};
}}

.stApp p,
.stApp li,
.stApp label,
.stApp h1,
.stApp h2,
.stApp h3,
.stApp h4 {{
    color: {text_color};
}}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {{
    color: {text_color} !important;
}}

.main-title {{
    font-size: 38px;
    font-weight: 800;
    color: {accent_color} !important;
}}

.subtitle {{
    color: {muted_color} !important;
    font-size: 16px;
}}

.dashboard-card {{
    background: linear-gradient(
        135deg,
        {card_background},
        {sidebar_background}
    );
    border: 1px solid {border_color};
    border-radius: 16px;
    padding: 22px;
    min-height: 120px;
    margin-bottom: 10px;
}}

.dashboard-card h3 {{
    color: {muted_color} !important;
    font-size: 14px;
}}

.dashboard-card p {{
    color: {accent_color} !important;
    font-size: 27px;
    font-weight: 800;
}}

.info-card {{
    background: {card_background};
    border: 1px solid {border_color};
    border-radius: 14px;
    padding: 18px;
    margin-bottom: 12px;
}}

.info-card h4 {{
    color: {accent_color} !important;
}}

.info-card p {{
    color: {muted_color} !important;
}}

.stTextInput input,
.stNumberInput input,
.stTextArea textarea {{
    background-color: {input_background} !important;
    color: {text_color} !important;
    border: 1px solid {border_color} !important;
    border-radius: 9px !important;
}}

div[data-baseweb="select"] > div {{
    background-color: {input_background} !important;
    border-color: {border_color} !important;
}}

div.stButton > button {{
    background: linear-gradient(
        135deg,
        #673ab7,
        #9c27b0
    );
    color: white !important;
    border: none;
    border-radius: 10px;
    font-weight: 600;
    min-height: 42px;
}}

div.stButton > button:hover {{
    background: linear-gradient(
        135deg,
        #512da8,
        #7b1fa2
    );
    color: white !important;
}}

div[data-testid="stMetric"] {{
    background: {card_background};
    border: 1px solid {border_color};
    padding: 15px;
    border-radius: 12px;
}}

div[data-testid="stMetricValue"] {{
    color: {accent_color} !important;
}}

[data-testid="stExpander"] {{
    background: {card_background};
    border: 1px solid {border_color};
    border-radius: 10px;
}}

[data-testid="stChatMessage"] {{
    background: {card_background};
    border: 1px solid {border_color};
    border-radius: 14px;
    padding: 12px;
    margin-bottom: 12px;
}}

[data-testid="stChatInput"] {{
    border-color: {accent_color} !important;
}}

.footer {{
    text-align: center;
    color: {muted_color} !important;
    font-size: 13px;
    padding: 20px;
}}

hr {{
    border-color: {border_color} !important;
}}

@media (max-width: 768px) {{

    .main-title {{
        font-size: 28px;
    }}

    .dashboard-card {{
        padding: 15px;
    }}

}}

</style>
""", unsafe_allow_html=True)


# ==========================================
# 7. SIDEBAR NAVIGATION
# ==========================================

st.sidebar.markdown(f"""
<h1 style="color:{accent_color};font-size:27px;">
⚡ ElectroCalc AI
</h1>

<p style="color:{muted_color};">
Smart Electronics Engineering Assistant
</p>
""", unsafe_allow_html=True)

st.sidebar.divider()


# ==========================================
# 8. CHAT HISTORY SIDEBAR
# ==========================================

st.sidebar.subheader("💬 Chat History")

if st.sidebar.button(
    "➕ New Chat",
    use_container_width=True
):

    create_new_chat()
    st.rerun()


if st.session_state.saved_chats:

    sorted_chats = sorted(
        st.session_state.saved_chats.items(),
        key=lambda item: item[1].get("updated_at", ""),
        reverse=True
    )

    for chat_id, chat_data in sorted_chats:

        title = chat_data.get("title", "New Chat")

        is_current = (
            chat_id == st.session_state.current_chat_id
        )

        label = f"📌 {title}" if is_current else f"💬 {title}"

        col1, col2 = st.sidebar.columns([4, 1])

        with col1:

            if st.button(
                label,
                key=f"open_chat_{chat_id}",
                use_container_width=True
            ):

                open_chat(chat_id)
                st.rerun()

        with col2:

            if st.button(
                "🗑️",
                key=f"delete_chat_{chat_id}",
                help="Delete this conversation"
            ):

                delete_chat(chat_id)
                st.rerun()


if st.session_state.saved_chats:

    if st.sidebar.button(
        "Clear All Chat History",
        use_container_width=True
    ):

        st.session_state.confirm_clear_chats = True


if st.session_state.confirm_clear_chats:

    st.sidebar.warning(
        "Are you sure you want to delete all conversations?"
    )

    confirm_col1, confirm_col2 = st.sidebar.columns(2)

    with confirm_col1:

        if st.button("Yes, Delete", key="confirm_delete_all"):

            clear_all_chats()
            st.session_state.confirm_clear_chats = False
            create_new_chat()
            st.rerun()

    with confirm_col2:

        if st.button("Cancel", key="cancel_delete_all"):

            st.session_state.confirm_clear_chats = False
            st.rerun()


st.sidebar.divider()


# ==========================================
# 9. APPEARANCE
# ==========================================

st.sidebar.subheader("⚙️ Appearance")

st.sidebar.selectbox(
    "Select Theme",
    ["Light", "Dark"],
    key="theme_mode"
)

st.sidebar.divider()


# ==========================================
# 10. NAVIGATION
# ==========================================

st.sidebar.subheader("🧭 Navigation")

sidebar_search = st.sidebar.text_input(
    "Search Tools",
    placeholder="Search calculators..."
)

filtered_tools = [
    tool for tool in tools
    if sidebar_search.lower() in tool.lower()
]

if filtered_tools:

    sidebar_selection = st.sidebar.selectbox(
        "Choose a Tool",
        filtered_tools,
        key="sidebar_tool_selection"
    )

else:

    st.sidebar.warning("No matching tools found.")
    sidebar_selection = "Dashboard"


selected_tool = st.session_state.global_selected_tool

if selected_tool == "Dashboard":

    selected_tool = sidebar_selection

else:

    st.session_state.global_selected_tool = "Dashboard"


# ==========================================
# 11. CALCULATION HISTORY
# ==========================================

st.sidebar.divider()

with st.sidebar.expander("📜 Calculation History"):

    if st.session_state.calculation_history:

        for item in st.session_state.calculation_history[:10]:

            st.write(f"**{item['name']}**")
            st.caption(item["result"])
            st.divider()

        if st.button("Clear Calculation History"):

            st.session_state.calculation_history = []
            st.rerun()

    else:

        st.info("No calculations yet.")


# ==========================================
# 12. MAIN HEADER AND GLOBAL SEARCH
# ==========================================

st.markdown("""
<div class="main-title">⚡ ElectroCalc AI</div>

<div class="subtitle">
AI-powered electrical and electronics engineering calculators, formula library, circuit simulators, and AI learning tools for students.
</div>
""", unsafe_allow_html=True)

st.divider()

st.subheader("🔍 Global Engineering Search")

global_search = st.text_input(
    "Search calculators, formulas and circuit topics",
    placeholder="Try: Ohm's Law, MOSFET, KCL, RLC, Transformer...",
    key="global_engineering_search"
)

if global_search.strip():

    query = global_search.lower().strip()
    results = []

    for tool, keywords in search_database.items():

        searchable = (
            tool + " " + " ".join(keywords)
        ).lower()

        if query in searchable:
            results.append(tool)

    if results:

        st.success(
            f"Found {len(results)} matching sections."
        )

        for index, result in enumerate(results):

            col1, col2 = st.columns([4, 1])

            with col1:
                st.write(f"⚡ **{result}**")

            with col2:

                if st.button(
                    "Open",
                    key=f"global_open_{index}"
                ):

                    st.session_state.global_selected_tool = result
                    st.rerun()

    else:

        st.info("No matching results. Try another keyword.")

st.divider()


# ==========================================
# 13. DASHBOARD
# ==========================================

if selected_tool == "Dashboard":

    st.header("Welcome to ElectroCalc AI 👋")

    st.write(
        "Explore engineering calculators, learn circuit concepts "
        "and solve engineering problems with AI."
    )

    st.subheader("📊 Your Engineering Workspace")

    col1, col2, col3 = st.columns(3)

    with col1:

        st.markdown("""
        <div class="dashboard-card">
        <h3>Engineering Tools</h3>
        <p>19+</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:

        st.markdown("""
        <div class="dashboard-card">
        <h3>Circuit Simulators</h3>
        <p>04</p>
        </div>
        """, unsafe_allow_html=True)

    with col3:

        st.markdown(f"""
        <div class="dashboard-card">
        <h3>Previous Calculations</h3>
        <p>{len(st.session_state.calculation_history)}</p>
        </div>
        """, unsafe_allow_html=True)

    st.divider()

    st.subheader("🚀 Explore ElectroCalc AI")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("""
        <div class="info-card">
        <h4>🔌 Engineering Calculators</h4>
        <p>
        Calculate voltage, current, resistance,
        power, reactance and resonance.
        </p>
        </div>

        <div class="info-card">
        <h4>📘 Formula Library</h4>
        <p>Explore important engineering formulas.</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:

        st.markdown("""
        <div class="info-card">
        <h4>🤖 AI Engineering Tutor</h4>
        <p>
        Ask engineering questions and receive
        step-by-step explanations.
        </p>
        </div>

        <div class="info-card">
        <h4>⚡ Circuit Learning</h4>
        <p>
        Understand series, parallel, RC and RLC circuits.
        </p>
        </div>
        """, unsafe_allow_html=True)

    st.subheader("🕘 Recent Calculations")

    for item in st.session_state.calculation_history[:5]:

        st.write(
            f"**{item['name']}** — {item['result']}"
        )

    if not st.session_state.calculation_history:

        st.info("Your calculation history will appear here.")


# ==========================================
# 14. OHM'S LAW
# ==========================================

elif selected_tool == "Ohm's Law":

    st.header("🔌 Ohm's Law Calculator")

    st.latex(r"V=I\times R")

    st.info("Enter any two known values.")

    c1, c2, c3 = st.columns(3)

    voltage = c1.number_input(
        "Voltage (V)",
        min_value=0.0,
        key="ohm_v"
    )

    current = c2.number_input(
        "Current (A)",
        min_value=0.0,
        key="ohm_i"
    )

    resistance = c3.number_input(
        "Resistance (Ω)",
        min_value=0.0,
        key="ohm_r"
    )

    if st.button("Calculate Ohm's Law"):

        if voltage > 0 and current > 0:

            result = voltage / current
            label, unit = "Resistance", "Ω"

        elif voltage > 0 and resistance > 0:

            result = voltage / resistance
            label, unit = "Current", "A"

        elif current > 0 and resistance > 0:

            result = current * resistance
            label, unit = "Voltage", "V"

        else:

            st.warning(
                "Enter any two values greater than zero."
            )

            result = None

        if result is not None:

            st.success(
                f"{label} = {result:.4f} {unit}"
            )

            record_calculation(
                "Ohm's Law",
                f"{result:.4f} {unit}"
            )


# ==========================================
# 15. VOLTAGE DIVIDER
# ==========================================

elif selected_tool == "Voltage Divider":

    st.header("⚡ Voltage Divider Calculator")

    st.code(
        "Vin\n"
        " |\n"
        "[R1]\n"
        " |\n"
        " +---- Vout\n"
        " |\n"
        "[R2]\n"
        " |\n"
        "GND"
    )

    voltage = st.number_input(
        "Input Voltage (V)",
        min_value=0.0,
        value=12.0,
        key="dv"
    )

    r1 = st.number_input(
        "R1 (Ω)",
        min_value=0.1,
        value=1000.0,
        key="dr1"
    )

    r2 = st.number_input(
        "R2 (Ω)",
        min_value=0.1,
        value=1000.0,
        key="dr2"
    )

    if st.button("Calculate Output Voltage"):

        result = calculators.calculate_voltage_divider(
            voltage, r1, r2
        )

        st.metric("Output Voltage", f"{result:.4f} V")

        st.latex(
            r"V_{out}=V_{in}\frac{R_2}{R_1+R_2}"
        )

        record_calculation(
            "Voltage Divider",
            f"{result:.4f} V"
        )


# ==========================================
# 16. POWER
# ==========================================

elif selected_tool == "Power":

    st.header("⚡ Electrical Power Calculator")

    voltage = st.number_input(
        "Voltage (V)",
        min_value=0.0,
        key="pv"
    )

    current = st.number_input(
        "Current (A)",
        min_value=0.0,
        key="pi"
    )

    if st.button("Calculate Power"):

        result = calculators.calculate_power(
            voltage, current
        )

        st.success(f"Power = {result:.4f} W")

        st.latex(r"P=V\times I")

        record_calculation(
            "Power",
            f"{result:.4f} W"
        )


# ==========================================
# 17. SERIES RESISTANCE
# ==========================================

elif selected_tool == "Series Resistance":

    st.header("Series Resistance Calculator")

    r1 = st.number_input("R1 (Ω)", min_value=0.0, key="sr1")
    r2 = st.number_input("R2 (Ω)", min_value=0.0, key="sr2")
    r3 = st.number_input("R3 (Ω)", min_value=0.0, key="sr3")

    if st.button("Calculate Resistance"):

        result = calculators.calculate_resistance_series(
            [r1, r2, r3]
        )

        st.success(f"Total Resistance = {result:.4f} Ω")

        st.latex(r"R_T=R_1+R_2+R_3")

        record_calculation(
            "Series Resistance",
            f"{result:.4f} Ω"
        )


# ==========================================
# 18. PARALLEL RESISTANCE
# ==========================================

elif selected_tool == "Parallel Resistance":

    st.header("Parallel Resistance Calculator")

    r1 = st.number_input("R1 (Ω)", min_value=0.1, key="pr1")
    r2 = st.number_input("R2 (Ω)", min_value=0.1, key="pr2")
    r3 = st.number_input("R3 (Ω)", min_value=0.1, key="pr3")

    if st.button("Calculate Parallel Resistance"):

        result = calculators.calculate_resistance_parallel(
            [r1, r2, r3]
        )

        st.success(
            f"Equivalent Resistance = {result:.4f} Ω"
        )

        st.latex(
            r"\frac{1}{R_T}="
            r"\frac{1}{R_1}+\frac{1}{R_2}+\frac{1}{R_3}"
        )

        record_calculation(
            "Parallel Resistance",
            f"{result:.4f} Ω"
        )


# ==========================================
# 19. FREQUENCY
# ==========================================

elif selected_tool == "Frequency":

    st.header("Frequency Calculator")

    period = st.number_input(
        "Time Period (seconds)",
        min_value=0.0,
        key="fp"
    )

    if st.button("Calculate Frequency"):

        if period > 0:

            result = calculators.calculate_frequency(period)

            st.success(f"Frequency = {result:.4f} Hz")

            st.latex(r"f=\frac{1}{T}")

            record_calculation(
                "Frequency",
                f"{result:.4f} Hz"
            )

        else:

            st.warning(
                "Time period must be greater than zero."
            )


# ==========================================
# 20. CAPACITOR CHARGE
# ==========================================

elif selected_tool == "Capacitor Charge":

    st.header("Capacitor Charge Calculator")

    capacitance = st.number_input(
        "Capacitance (F)",
        min_value=0.0,
        key="cc"
    )

    voltage = st.number_input(
        "Voltage (V)",
        min_value=0.0,
        key="cv"
    )

    if st.button("Calculate Charge"):

        result = calculators.calculate_capacitor_charge(
            capacitance, voltage
        )

        st.success(f"Charge = {result:.6f} C")

        st.latex(r"Q=CV")

        record_calculation(
            "Capacitor Charge",
            f"{result:.6f} C"
        )


# ==========================================
# 21. CAPACITOR ENERGY
# ==========================================

elif selected_tool == "Capacitor Energy":

    st.header("Capacitor Energy Calculator")

    capacitance = st.number_input(
        "Capacitance (F)",
        min_value=0.0,
        key="ec"
    )

    voltage = st.number_input(
        "Voltage (V)",
        min_value=0.0,
        key="ev"
    )

    if st.button("Calculate Capacitor Energy"):

        if capacitance > 0:

            result = calculators.calculate_capacitor_energy(
                capacitance, voltage
            )

            st.success(f"Stored Energy = {result:.6f} J")

            st.latex(r"E=\frac{1}{2}CV^2")

            record_calculation(
                "Capacitor Energy",
                f"{result:.6f} J"
            )

        else:

            st.warning(
                "Capacitance must be greater than zero."
            )


# ==========================================
# 22. INDUCTOR ENERGY
# ==========================================

elif selected_tool == "Inductor Energy":

    st.header("Inductor Energy Calculator")

    inductance = st.number_input(
        "Inductance (H)",
        min_value=0.0,
        key="il"
    )

    current = st.number_input(
        "Current (A)",
        min_value=0.0,
        key="ii"
    )

    if st.button("Calculate Inductor Energy"):

        if inductance > 0:

            result = calculators.calculate_inductor_energy(
                inductance, current
            )

            st.success(f"Stored Energy = {result:.6f} J")

            st.latex(r"E=\frac{1}{2}LI^2")

            record_calculation(
                "Inductor Energy",
                f"{result:.6f} J"
            )

        else:

            st.warning(
                "Inductance must be greater than zero."
            )


# ==========================================
# 23. INDUCTIVE REACTANCE
# ==========================================

elif selected_tool == "Inductive Reactance":

    st.header("Inductive Reactance Calculator")

    frequency = st.number_input(
        "Frequency (Hz)",
        min_value=0.0,
        key="xlf"
    )

    inductance = st.number_input(
        "Inductance (H)",
        min_value=0.0,
        key="xll"
    )

    if st.button("Calculate Inductive Reactance"):

        if frequency > 0 and inductance > 0:

            result = calculators.calculate_inductive_reactance(
                frequency, inductance
            )

            st.success(f"XL = {result:.4f} Ω")

            st.latex(r"X_L=2\pi fL")

            record_calculation(
                "Inductive Reactance",
                f"{result:.4f} Ω"
            )

        else:

            st.warning("Enter values greater than zero.")


# ==========================================
# 24. CAPACITIVE REACTANCE
# ==========================================

elif selected_tool == "Capacitive Reactance":

    st.header("Capacitive Reactance Calculator")

    frequency = st.number_input(
        "Frequency (Hz)",
        min_value=0.0,
        key="xcf"
    )

    capacitance = st.number_input(
        "Capacitance (F)",
        min_value=0.0,
        key="xcc"
    )

    if st.button("Calculate Capacitive Reactance"):

        if frequency > 0 and capacitance > 0:

            result = calculators.calculate_capacitive_reactance(
                frequency, capacitance
            )

            st.success(f"XC = {result:.4f} Ω")

            st.latex(r"X_C=\frac{1}{2\pi fC}")

            record_calculation(
                "Capacitive Reactance",
                f"{result:.4f} Ω"
            )

        else:

            st.warning("Enter values greater than zero.")


# ==========================================
# 25. RESONANT FREQUENCY
# ==========================================

elif selected_tool == "Resonant Frequency":

    st.header("Resonant Frequency Calculator")

    inductance = st.number_input(
        "Inductance (H)",
        min_value=0.0,
        key="rfl"
    )

    capacitance = st.number_input(
        "Capacitance (F)",
        min_value=0.0,
        key="rfc"
    )

    if st.button("Calculate Resonant Frequency"):

        if inductance > 0 and capacitance > 0:

            result = calculators.calculate_resonant_frequency(
                inductance, capacitance
            )

            st.success(
                f"Resonant Frequency = {result:.4f} Hz"
            )

            st.latex(r"f_r=\frac{1}{2\pi\sqrt{LC}}")

            record_calculation(
                "Resonant Frequency",
                f"{result:.4f} Hz"
            )

        else:

            st.warning("Enter values greater than zero.")


# ==========================================
# 26. FORMULA LIBRARY
# ==========================================

elif selected_tool == "Formula Library":

    st.header("📘 Electronics Formula Library")

    formula_library = {

        "Basic Electrical & Electronics": {

            "Ohm's Law": "V = I × R",
            "Voltage Divider": "Vout = Vin × R2 / (R1 + R2)",
            "Electrical Power": "P = V × I",
            "Series Resistance": "RT = R1 + R2 + R3",
            "Parallel Resistance": "1/RT = 1/R1 + 1/R2 + 1/R3",
            "Frequency": "f = 1/T",
            "Capacitor Charge": "Q = C × V",
            "Capacitor Energy": "E = 1/2 × C × V²",
            "Inductor Energy": "E = 1/2 × L × I²",
            "Inductive Reactance": "XL = 2πfL",
            "Capacitive Reactance": "XC = 1/(2πfC)",
            "Resonant Frequency": "fr = 1/(2π√LC)"
        },

        "Analog Electronics": {

            "BJT Collector Current": "IC = β × IB",
            "BJT Emitter Current": "IE = IC + IB",
            "Current Gain": "β = IC / IB",
            "Transconductance": "gm = IC / VT",
            "JFET Drain Current": "ID = IDSS(1 - VGS/VP)²",
            "RC Time Constant": "τ = R × C",
            "RC Phase Shift Oscillator": "f = 1/(2πRC√6)",
            "Barkhausen Criterion": "|Aβ| = 1; Phase = 0° or 360°"
        },

        "Digital Electronics": {

            "Number of Combinations": "N = 2ⁿ",
            "AND Gate": "Y = A · B",
            "OR Gate": "Y = A + B",
            "NOT Gate": "Y = A̅",
            "NAND Gate": "Y = (A · B)̅",
            "NOR Gate": "Y = (A + B)̅",
            "XOR Gate": "Y = A ⊕ B",
            "XNOR Gate": "Y = (A ⊕ B)̅",
            "Half Adder Sum": "S = A ⊕ B",
            "Half Adder Carry": "C = A · B",
            "Full Adder Sum": "S = A ⊕ B ⊕ Cin",
            "Full Adder Carry": "Cout = AB + ACin + BCin"
        },

        "Electrical Machines": {

            "DC Generator EMF": "Eg = PΦZN / (60A)",
            "DC Motor Back EMF": "Eb = V - IaRa",
            "DC Motor Torque": "T ∝ ΦIa",
            "Transformer EMF": "E = 4.44fNΦm",
            "Transformer Turns Ratio": "V1/V2 = N1/N2",
            "Synchronous Speed": "Ns = 120f/P",
            "Slip": "s = (Ns - N)/Ns",
            "Three Phase Power": "P = √3 × VL × IL × cosφ",
            "Efficiency": "η = Output / Input × 100%"
        },

        "Network Theory": {

            "KCL": "ΣI entering = ΣI leaving",
            "KVL": "ΣV around a closed loop = 0",
            "Series RLC Impedance": "Z = √[R² + (XL - XC)²]",
            "RC Time Constant": "τ = RC",
            "RL Time Constant": "τ = L/R",
            "Thevenin's Theorem": "VTH = Open-circuit voltage",
            "Norton's Theorem": "IN = Short-circuit current",
            "Maximum Power Transfer": "RL = RTH (DC resistive network)",
            "Average AC Power": "P = VI cosφ"
        }
    }

    subject = st.selectbox(
        "Select Engineering Subject",
        list(formula_library.keys())
    )

    formula_search = st.text_input(
        "Search Formula",
        placeholder="Search formula name or expression..."
    )

    found = False

    for name, formula in formula_library[subject].items():

        if formula_search.lower() in (
            name + " " + formula
        ).lower():

            found = True

            with st.expander(name):
                st.code(formula)

    if not found:
        st.info("No matching formulas found.")

    st.divider()

    st.subheader("📏 SI Units Reference")

    units = {

        "Voltage": "Volt (V)",
        "Current": "Ampere (A)",
        "Resistance": "Ohm (Ω)",
        "Power": "Watt (W)",
        "Capacitance": "Farad (F)",
        "Inductance": "Henry (H)",
        "Frequency": "Hertz (Hz)",
        "Charge": "Coulomb (C)",
        "Energy": "Joule (J)",
        "Magnetic Flux": "Weber (Wb)",
        "Magnetic Flux Density": "Tesla (T)"
    }

    for quantity, unit in units.items():
        st.write(f"**{quantity}:** {unit}")


# ==========================================
# 27. CIRCUIT LEARNING
# ==========================================


# ==========================================
# 27. CIRCUIT AND COMPONENT LEARNING
# ==========================================

elif selected_tool == "Circuit Learning":

    st.header("🔌 Circuit and Component Learning")

    learning_type = st.radio(
        "Choose Learning Category",
        ["Circuit Learning", "Component Learning"],
        horizontal=True
    )

    # --------------------------------------
    # COMPONENT LEARNING
    # --------------------------------------

    if learning_type == "Component Learning":

        st.subheader("Electronic Component Library")

        components = {

            "Resistor": {
                "definition": "A resistor is a passive component that opposes the flow of electric current.",
                "symbol": "---/\\/\\/---",
                "construction": "It is commonly made using carbon film, metal film or wire-wound materials.",
                "working": "When current flows through a resistor, a voltage drop develops across it. Electrical energy is dissipated as heat.",
                "formula": r"V=IR",
                "applications": "Current limiting, voltage division, biasing and pull-up or pull-down circuits.",
                "advantages": "Simple, low cost and reliable.",
                "limitations": "Dissipates electrical energy as heat."
            },

            "Capacitor": {
                "definition": "A capacitor is a passive component that stores electrical energy in an electric field.",
                "symbol": "---| |---",
                "construction": "It consists of two conducting plates separated by an insulating material called a dielectric.",
                "working": "When voltage is applied, opposite charges accumulate on the two plates. The capacitor can charge and discharge.",
                "formula": r"Q=CV",
                "applications": "Filtering, coupling, decoupling, timing and energy storage.",
                "advantages": "Useful for storing charge and filtering signals.",
                "limitations": "Its voltage rating and capacitance depend on the component type."
            },

            "Inductor": {
                "definition": "An inductor is a passive component that stores energy in a magnetic field.",
                "symbol": "---((((---",
                "construction": "It is generally made using a conducting wire wound into a coil. Some inductors use a magnetic core.",
                "working": "When current flows through the coil, a magnetic field is produced. The inductor opposes changes in current.",
                "formula": r"V=L\\frac{dI}{dt}",
                "applications": "Filters, transformers, power supplies and oscillators.",
                "advantages": "Stores magnetic energy and helps control current changes.",
                "limitations": "Can be bulky and may have winding resistance."
            },

            "PN Junction Diode": {
                "definition": "A PN junction diode is a semiconductor device that mainly allows current in one direction.",
                "symbol": "---|>|---",
                "construction": "It is formed by joining P-type and N-type semiconductor materials.",
                "working": "In forward bias, the depletion region becomes narrower and current can flow. In reverse bias, the depletion region widens and only a small leakage current normally flows.",
                "formula": "Silicon diode forward voltage is approximately 0.7 V under typical conditions.",
                "applications": "Rectifiers, protection circuits, switching and signal detection.",
                "advantages": "Small size and simple construction.",
                "limitations": "Has a forward voltage drop and a reverse voltage rating."
            },

            "LED": {
                "definition": "An LED is a light-emitting diode that produces light when forward biased.",
                "symbol": "---|>|---  ↗ ↗",
                "construction": "It is made from semiconductor materials that emit light when electrons and holes recombine.",
                "working": "When forward current flows, energy is released as light.",
                "formula": "Use a suitable series resistor to limit LED current.",
                "applications": "Indicators, displays, lighting and optical communication.",
                "advantages": "Low power consumption and long operating life.",
                "limitations": "Requires correct polarity and current limiting."
            },

            "BJT Transistor": {
                "definition": "A Bipolar Junction Transistor is a three-terminal semiconductor device used for amplification and switching.",
                "symbol": "NPN / PNP transistor: Base, Collector and Emitter.",
                "construction": "It contains three semiconductor regions: emitter, base and collector. It is available as NPN and PNP types.",
                "working": "A small base current controls a larger collector current in the active region.",
                "formula": r"I_C\\approx\\beta I_B",
                "applications": "Amplifiers, electronic switches and signal processing.",
                "advantages": "Can provide current amplification.",
                "limitations": "Requires suitable biasing and can consume base-drive current."
            },

            "MOSFET": {
                "definition": "A Metal Oxide Semiconductor Field Effect Transistor is a voltage-controlled semiconductor device.",
                "symbol": "Gate, Drain and Source terminals.",
                "construction": "It has a gate electrode insulated from the semiconductor channel by a thin insulating layer.",
                "working": "The gate-to-source voltage controls the conductivity of the channel between drain and source.",
                "formula": r"V_{GS}=V_G-V_S",
                "applications": "Power switching, motor control, digital circuits and amplifiers.",
                "advantages": "High input impedance and efficient switching when properly selected.",
                "limitations": "Can be sensitive to electrostatic discharge and maximum gate voltage."
            }
        }

        component_name = st.selectbox(
            "Select an Electronic Component",
            list(components.keys())
        )

        component = components[component_name]

        st.divider()

        st.subheader(f"📘 {component_name}")

        st.markdown("### 1. Definition")
        st.write(component["definition"])

        st.markdown("### 2. Circuit Symbol / Terminals")
        st.code(component["symbol"])

        st.markdown("### 3. Construction")
        st.write(component["construction"])

        st.markdown("### 4. Working Principle")
        st.write(component["working"])

        st.markdown("### 5. Important Formula / Information")
        if component_name in ["Resistor", "Capacitor", "Inductor", "BJT Transistor", "MOSFET"]:
            st.latex(component["formula"])
        else:
            st.info(component["formula"])

        st.markdown("### 6. Applications")
        st.write(component["applications"])

        st.markdown("### 7. Advantages")
        st.write(component["advantages"])

        st.markdown("### 8. Limitations")
        st.write(component["limitations"])

    # --------------------------------------
    # CIRCUIT LEARNING
    # --------------------------------------

    else:

        st.subheader("Basic Circuit Library")

        circuit = st.selectbox(
            "Choose a Circuit",
            [
                "Series Circuit",
                "Parallel Circuit",
                "RC Circuit",
                "RLC Circuit"
            ]
        )

        if circuit == "Series Circuit":

            st.subheader("Series Circuit")

            st.code(
                "+---[ R1 ]---[ R2 ]---+\n"
                "|                     |\n"
                "+------ Battery ------+"
            )

            st.latex(r"R_T=R_1+R_2")

            st.write("""
            - Resistors are connected one after another.
            - The same current flows through all resistors.
            - Supply voltage divides across the resistors.
            """)

        elif circuit == "Parallel Circuit":

            st.subheader("Parallel Circuit")

            st.code(
                "+----------+----------+\n"
                "|          |          |\n"
                "[R1]      [R2]         |\n"
                "|          |          |\n"
                "+----------+----------+"
            )

            st.latex(
                r"\\frac{1}{R_T}="
                r"\\frac{1}{R_1}+\\frac{1}{R_2}"
            )

            st.write("""
            - Components share common connection nodes.
            - Voltage is the same across each branch.
            - Current divides between branches.
            """)

        elif circuit == "RC Circuit":

            st.subheader("RC Circuit")

            st.code(
                "+------[ R ]------+\n"
                "|                 |\n"
                "|                --- C\n"
                "|                ---\n"
                "+------ Battery --+"
            )

            st.latex(r"\\tau=RC")

            st.write("""
            - An RC circuit contains a resistor and capacitor.
            - The capacitor charges and discharges.
            - The time constant controls the response.
            """)

        else:

            st.subheader("RLC Circuit")

            st.code(
                "+---[ R ]---( L )---||---+\n"
                "|                   C    |\n"
                "+------ AC Supply -------+"
            )

            st.latex(
                r"f_r=\\frac{1}{2\\pi\\sqrt{LC}}"
            )

            st.write("""
            - An RLC circuit contains a resistor, inductor and capacitor.
            - It can produce electrical resonance.
            - At resonance, inductive reactance equals capacitive reactance.
            """)


# ==========================================
# 28. SERIES CIRCUIT SIMULATOR
# ==========================================

elif selected_tool == "Series Circuit Simulator":

    st.header("🔌 Series Circuit Simulator")

    st.code(
        "+---[ R1 ]---[ R2 ]---[ R3 ]---+\n"
        "|          DC Supply           |"
    )

    voltage = st.number_input(
        "Supply Voltage (V)",
        min_value=0.0,
        value=12.0,
        key="ssv"
    )

    r1 = st.number_input(
        "R1 (Ω)",
        min_value=0.1,
        value=10.0,
        key="ss1"
    )

    r2 = st.number_input(
        "R2 (Ω)",
        min_value=0.1,
        value=20.0,
        key="ss2"
    )

    r3 = st.number_input(
        "R3 (Ω)",
        min_value=0.1,
        value=30.0,
        key="ss3"
    )

    if st.button("Simulate Series Circuit"):

        total_r = r1 + r2 + r3
        current = voltage / total_r

        st.metric("Total Resistance", f"{total_r:.3f} Ω")
        st.metric("Current", f"{current:.4f} A")

        st.write(f"Voltage across R1: {current*r1:.4f} V")
        st.write(f"Voltage across R2: {current*r2:.4f} V")
        st.write(f"Voltage across R3: {current*r3:.4f} V")

        record_calculation(
            "Series Circuit",
            f"{current:.4f} A"
        )


# ==========================================
# 29. PARALLEL CIRCUIT SIMULATOR
# ==========================================

elif selected_tool == "Parallel Circuit Simulator":

    st.header("🔌 Parallel Circuit Simulator")

    voltage = st.number_input(
        "Supply Voltage (V)",
        min_value=0.0,
        value=12.0,
        key="psv"
    )

    r1 = st.number_input(
        "Branch R1 (Ω)",
        min_value=0.1,
        value=10.0,
        key="ps1"
    )

    r2 = st.number_input(
        "Branch R2 (Ω)",
        min_value=0.1,
        value=20.0,
        key="ps2"
    )

    r3 = st.number_input(
        "Branch R3 (Ω)",
        min_value=0.1,
        value=30.0,
        key="ps3"
    )

    if st.button("Simulate Parallel Circuit"):

        total_r = calculators.calculate_resistance_parallel(
            [r1, r2, r3]
        )

        i1 = voltage / r1
        i2 = voltage / r2
        i3 = voltage / r3

        total_current = i1 + i2 + i3

        st.metric("Equivalent Resistance", f"{total_r:.3f} Ω")
        st.metric("Total Current", f"{total_current:.4f} A")

        st.write(f"R1 Current: {i1:.4f} A")
        st.write(f"R2 Current: {i2:.4f} A")
        st.write(f"R3 Current: {i3:.4f} A")

        record_calculation(
            "Parallel Circuit",
            f"{total_current:.4f} A"
        )


# ==========================================
# 30. RC CIRCUIT SIMULATOR
# ==========================================

elif selected_tool == "RC Circuit Simulator":

    st.header("🔌 RC Circuit Simulator")

    mode = st.selectbox(
        "Operation",
        ["Charging", "Discharging"]
    )

    voltage = st.number_input(
        "Supply / Initial Voltage (V)",
        min_value=0.0,
        value=12.0,
        key="rcv"
    )

    resistance = st.number_input(
        "Resistance (Ω)",
        min_value=0.1,
        value=1000.0,
        key="rcr"
    )

    capacitance = st.number_input(
        "Capacitance (F)",
        min_value=0.000001,
        value=0.001,
        format="%.6f",
        key="rcc"
    )

    time_value = st.number_input(
        "Time (seconds)",
        min_value=0.0,
        value=1.0,
        key="rct"
    )

    if st.button("Simulate RC Circuit"):

        tau = resistance * capacitance

        if mode == "Charging":

            capacitor_voltage = voltage * (
                1 - math.exp(-time_value / tau)
            )

        else:

            capacitor_voltage = voltage * math.exp(
                -time_value / tau
            )

        st.metric("Time Constant", f"{tau:.6f} s")

        st.metric(
            "Capacitor Voltage",
            f"{capacitor_voltage:.4f} V"
        )

        record_calculation(
            "RC Circuit",
            f"{capacitor_voltage:.4f} V"
        )


# ==========================================
# 31. RLC CIRCUIT SIMULATOR
# ==========================================

elif selected_tool == "RLC Circuit Simulator":

    st.header("🔌 Series RLC Circuit Simulator")

    voltage = st.number_input(
        "AC Supply Voltage (V RMS)",
        min_value=0.0,
        value=12.0,
        key="rlcv"
    )

    resistance = st.number_input(
        "Resistance (Ω)",
        min_value=0.1,
        value=100.0,
        key="rlcr"
    )

    frequency = st.number_input(
        "Frequency (Hz)",
        min_value=0.1,
        value=50.0,
        key="rlcf"
    )

    inductance = st.number_input(
        "Inductance (H)",
        min_value=0.000001,
        value=0.1,
        format="%.6f",
        key="rlcl"
    )

    capacitance = st.number_input(
        "Capacitance (F)",
        min_value=0.000001,
        value=0.0001,
        format="%.6f",
        key="rlcc"
    )

    if st.button("Simulate RLC Circuit"):

        xl = 2 * math.pi * frequency * inductance

        xc = 1 / (
            2 * math.pi * frequency * capacitance
        )

        net_reactance = xl - xc

        impedance = math.sqrt(
            resistance**2 + net_reactance**2
        )

        current = voltage / impedance

        resonant_frequency = (
            calculators.calculate_resonant_frequency(
                inductance, capacitance
            )
        )

        phase_angle = math.degrees(
            math.atan2(net_reactance, resistance)
        )

        c1, c2, c3 = st.columns(3)

        c1.metric("XL", f"{xl:.3f} Ω")
        c2.metric("XC", f"{xc:.3f} Ω")
        c3.metric("Impedance", f"{impedance:.3f} Ω")

        c4, c5, c6 = st.columns(3)

        c4.metric("Current", f"{current:.4f} A")

        c5.metric(
            "Resonant Frequency",
            f"{resonant_frequency:.3f} Hz"
        )

        c6.metric("Phase Angle", f"{phase_angle:.2f}°")

        if math.isclose(xl, xc, rel_tol=1e-6):

            st.success(
                "Circuit is approximately at resonance."
            )

        elif xl > xc:

            st.info("Circuit is inductive.")

        else:

            st.info("Circuit is capacitive.")

        record_calculation(
            "RLC Circuit",
            f"{current:.4f} A"
        )


# ==========================================
# 32. AI TUTOR
# ==========================================

elif selected_tool == "AI Tutor":

    st.header("🤖 ElectroCalc AI Tutor")

    st.write(
        "Your personal engineering tutor for numerical problems, "
        "electronics concepts, circuits and programming."
    )

    st.caption("Powered by Google Gemini")

    # --------------------------------------
    # LEARNING MODE
    # --------------------------------------

    col1, col2 = st.columns([3, 1])

    with col1:

        tutor_mode = st.selectbox(
            "Choose Learning Mode",
            [
                "General Learning",
                "Simple English",
                "Numerical Problem Solver",
                "Exam Preparation",
                "Circuit Explanation"
            ],
            key="ai_tutor_mode"
        )

    with col2:

        st.write("")
        st.write("")

        if st.button(
            "🗑️ Clear Current Chat",
            use_container_width=True
        ):

            st.session_state.chat_history = []

            # Keep the current conversation but empty it.
            if st.session_state.current_chat_id:

                st.session_state.saved_chats[
                    st.session_state.current_chat_id
                ]["messages"] = []

                st.session_state.saved_chats[
                    st.session_state.current_chat_id
                ]["title"] = "New Chat"

                write_chats()

            st.rerun()

    # --------------------------------------
    # MODE DESCRIPTION
    # --------------------------------------

    mode_descriptions = {

        "General Learning":
            "Ask any engineering question.",

        "Simple English":
            "Understand difficult concepts using simple English.",

        "Numerical Problem Solver":
            "Solve numerical problems using six clear steps.",

        "Exam Preparation":
            "Prepare structured engineering answers for exams.",

        "Circuit Explanation":
            "Understand circuit components, connections and operation."
    }

    st.info(mode_descriptions[tutor_mode])

    st.divider()

    # --------------------------------------
    # SUGGESTED QUESTIONS
    # --------------------------------------

    st.subheader("💡 Suggested Questions")

    suggestions = [

        "Explain Ohm's Law with an example.",

        "Explain the working principle of a MOSFET.",

        "Solve a resistor circuit step by step.",

        "Explain KCL and KVL with examples."
    ]

    suggestion_cols = st.columns(2)

    selected_question = None

    for index, suggestion in enumerate(suggestions):

        with suggestion_cols[index % 2]:

            if st.button(
                suggestion,
                key=f"ai_suggestion_{index}",
                use_container_width=True
            ):

                selected_question = suggestion

    st.divider()

    # --------------------------------------
    # CHAT DISPLAY
    # --------------------------------------

    st.subheader("💬 Conversation")

    if not st.session_state.chat_history:

        st.info(
            "Your conversation will appear here. "
            "Choose a suggested question or type your own question below."
        )

    for message in st.session_state.chat_history:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

    # --------------------------------------
    # FOLLOW-UP QUESTIONS
    # --------------------------------------

    selected_followup = None

    if st.session_state.chat_history:

        st.divider()

        st.subheader("🔄 Follow-up Questions")

        followups = [

            "Explain this more simply.",

            "Give me a practical example.",

            "Explain the important formulas.",

            "Give me another example."
        ]

        followup_cols = st.columns(2)

        for index, followup in enumerate(followups):

            with followup_cols[index % 2]:

                if st.button(
                    followup,
                    key=f"ai_followup_{index}",
                    use_container_width=True
                ):

                    selected_followup = followup

    # --------------------------------------
    # CHAT INPUT
    # --------------------------------------

    typed_question = st.chat_input(
        "Ask your engineering question..."
    )

    question = (
        selected_question
        or selected_followup
        or typed_question
    )

    # --------------------------------------
    # MODE INSTRUCTIONS
    # --------------------------------------

    mode_instructions = {

        "General Learning":
            "Answer as a helpful engineering tutor. "
            "Explain clearly and accurately.",

        "Simple English":
            "Explain the answer in very simple English. "
            "Start from the basics and use easy examples.",

        "Numerical Problem Solver":
            "Solve the numerical problem using these six steps: "
            "1. Given Values. "
            "2. Required Quantity. "
            "3. Correct Formula. "
            "4. Substitution. "
            "5. Step-by-Step Calculation. "
            "6. Final Answer with SI Unit. "
            "Check the calculation carefully.",

        "Exam Preparation":
            "Give a well-organized engineering exam answer. "
            "Include definition, explanation, formulas, "
            "applications and conclusion when relevant. "
            "If the mark length is missing, ask the student "
            "which mark length they need.",

        "Circuit Explanation":
            "Explain the circuit components, connections, "
            "current flow, voltage distribution, working principle "
            "and applications. Use simple circuit diagrams when useful."
    }

    # --------------------------------------
    # GENERATE AI RESPONSE
    # --------------------------------------

    if question:

        enhanced_question = (
            mode_instructions[tutor_mode]
            + "\n\nStudent's question: "
            + question
        )

        # Make sure there is an active chat.
        if not st.session_state.current_chat_id:

            create_new_chat()

        previous_history = (
            st.session_state.chat_history.copy()
        )

        # Save user message.
        st.session_state.chat_history.append({
            "role": "user",
            "content": question
        })

        save_current_chat()

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):

            with st.spinner(
                "⚡ ElectroCalc AI is thinking..."
            ):

                try:

                    response = ai_engine.get_ai_response(
                        enhanced_question,
                        previous_history
                    )

                    if not response:
                        response = (
                            "I could not generate a response. "
                            "Please try again."
                        )

                except Exception as error:

                    response = (
                        "Sorry, an error occurred while generating "
                        "the response.\n\n"
                        f"Error: {error}"
                    )

            # Display AI response
            st.markdown(response)

            # ==========================================
            # AI TUTOR PDF DOWNLOAD
            # ==========================================

            try:

                ai_pdf = pdf_reports.generate_calculation_pdf(
                    title="ElectroCalc AI - AI Tutor Report",
                    given_values={
                        "Student Question": question
                    },
                    formula="AI Tutor Explanation",
                    steps=[response],
                    result="AI Tutor Answer Generated Successfully"
                )

                st.download_button(
                    label="📄 Download AI Tutor PDF",
                    data=ai_pdf,
                    file_name="ElectroCalc_AI_Tutor_Report.pdf",
                    mime="application/pdf",
                    key=f"ai_tutor_pdf_{uuid.uuid4().hex}"
                )

            except Exception as error:

                st.error(
                    f"AI Tutor PDF generation failed: {error}"
                )

               
        

        # Save assistant message.
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": response
        })

        save_current_chat()

       


# ==========================================
# 33. FOOTER
# ==========================================

st.divider()

st.markdown("""
<div class="footer">

⚡ <b>ElectroCalc AI</b><br>

Smart Electronics Engineering Assistant<br>

Built with Python, Streamlit and Google Gemini

</div>
""", unsafe_allow_html=True)
# ==========================================
# PDF DOWNLOAD SECTION
# ==========================================

if st.session_state.generated_pdf_reports:

    st.divider()
    st.subheader("📄 Download Calculation Reports")

    for report_name, pdf_bytes in (
        st.session_state.generated_pdf_reports.items()
    ):

        safe_name = (
            report_name.replace(" ", "_")
            .replace("'", "")
        )

        st.download_button(
            label=f"📥 Download {report_name} PDF",
            data=pdf_bytes,
            file_name=f"{safe_name}_Report.pdf",
            mime="application/pdf",
            key=f"pdf_download_{safe_name}"
        )
