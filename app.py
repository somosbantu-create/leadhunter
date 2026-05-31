import streamlit as st
import pandas as pd
import os
import time

# We use session state to persist the bot instance and data
if 'results_df' not in st.session_state:
    st.session_state.results_df = pd.DataFrame()
if 'bot_instance' not in st.session_state:
    st.session_state.bot_instance = None

st.set_page_config(page_title="LinkedIn Contacts Finder", layout="wide")

st.title("LinkedIn Contacts Finder & Messenger")

st.sidebar.header("LinkedIn Credentials")
st.sidebar.warning("You need to login to scrape data. Please use a secondary account if possible.")
li_email = st.sidebar.text_input("Email")
li_password = st.sidebar.text_input("Password", type="password")

if st.sidebar.button("Login"):
    if li_email and li_password:
        with st.spinner("Logging in..."):
            from linkedin_bot import LinkedInBot
            bot = LinkedInBot(headless=True)
            if bot.login(li_email, li_password):
                st.session_state.bot_instance = bot
                st.sidebar.success("Logged in successfully!")
            else:
                st.sidebar.error("Login failed. Check credentials.")
                bot.close()
    else:
        st.sidebar.error("Please enter email and password.")

if st.sidebar.button("Logout"):
    if st.session_state.bot_instance:
        st.session_state.bot_instance.close()
        st.session_state.bot_instance = None
        st.sidebar.success("Logged out and closed browser.")

st.header("1. Upload Companies List")
st.write("Upload an Excel or CSV file containing a column named 'Company'.")

uploaded_file = st.file_uploader("Choose a file", type=["csv", "xlsx"])

if uploaded_file is not None:
    try:
        if uploaded_file.name.endswith('.csv'):
            df_companies = pd.read_csv(uploaded_file)
        elif uploaded_file.name.endswith('.xlsx'):
            df_companies = pd.read_excel(uploaded_file)

        st.write("Preview of uploaded data:")
        st.dataframe(df_companies.head())

        if 'Company' in df_companies.columns:
            st.success("Found 'Company' column!")

            if st.button("Find Contacts"):
                if st.session_state.bot_instance is None:
                    st.error("Please login via the sidebar first.")
                else:
                    bot = st.session_state.bot_instance
                    all_results = []

                    # Progress bar for companies
                    progress_text = "Searching companies..."
                    my_bar = st.progress(0, text=progress_text)
                    num_companies = len(df_companies)

                    for i, row in df_companies.iterrows():
                        company_name = row['Company']
                        st.write(f"Searching for {company_name}...")
                        results = bot.search_company_employees(company_name, max_results=3)

                        # Extract contact info for each result
                        for result in results:
                            profile_url = result.get('Profile URL')
                            if profile_url and profile_url != "No URL":
                                st.write(f"  Extracting contact info for {result['Name']}...")
                                contact_info = bot.extract_contact_info(profile_url)
                                result['Contact Info'] = contact_info

                        all_results.extend(results)

                        # Update progress
                        progress = (i + 1) / num_companies
                        my_bar.progress(progress, text=f"Processed {i+1}/{num_companies} companies")
                        time.sleep(2) # Be polite

                    if all_results:
                        st.session_state.results_df = pd.DataFrame(all_results)
                        st.session_state.results_df.to_csv("results.csv", index=False)
                        st.success("Scraping complete!")
                    else:
                        st.warning("No results found.")

        else:
            st.error("The uploaded file must contain a column named 'Company'.")
    except Exception as e:
        st.error(f"Error reading file: {e}")

st.divider()

st.header("2. Search Results")
st.write("Extracted contacts will appear here.")

if not st.session_state.results_df.empty:
    st.dataframe(st.session_state.results_df)
elif os.path.exists("results.csv"):
     st.write("Loaded previous results:")
     st.session_state.results_df = pd.read_csv("results.csv")
     st.dataframe(st.session_state.results_df)

st.divider()

st.header("3. Send Custom Messages")
st.write("Select contacts and send a custom message.")

if not st.session_state.results_df.empty:
    # Create a nice label for multiselect
    contact_options = st.session_state.results_df.apply(lambda x: f"{x['Name']} - {x['Title']} ({x['Company']})", axis=1).tolist()

    selected_contact_labels = st.multiselect(
        "Select contacts to message:",
        options=contact_options
    )

    message_template = st.text_area(
        "Custom Message Template:",
        "Olá {nome}, vi que você trabalha como {cargo} na {empresa} e gostaria de me conectar!"
    )
    st.caption("Tip: Use {nome}, {cargo}, and {empresa} to personalize.")

    if st.button("Send Messages"):
        if st.session_state.bot_instance is None:
            st.error("Please login via the sidebar first.")
        elif not selected_contact_labels:
            st.warning("Please select at least one contact.")
        elif not message_template:
            st.warning("Please enter a message template.")
        else:
            bot = st.session_state.bot_instance
            with st.spinner("Sending messages..."):
                for label in selected_contact_labels:
                    # Extract data from the selected label back to DataFrame row
                    name_part = label.split(" - ")[0]
                    row = st.session_state.results_df[st.session_state.results_df['Name'] == name_part].iloc[0]

                    nome = row['Name']
                    cargo = row['Title']
                    empresa = row['Company']
                    profile_url = row['Profile URL']

                    if profile_url and profile_url != "No URL":
                        custom_msg = message_template.replace("{nome}", nome).replace("{cargo}", cargo).replace("{empresa}", empresa)
                        st.write(f"Sending to {nome}: '{custom_msg}'")

                        success = bot.send_message(profile_url, custom_msg)
                        if success:
                            st.success(f"Message sent to {nome}.")
                        else:
                            st.error(f"Failed to send to {nome}.")
                        time.sleep(3) # Wait between messages
                    else:
                        st.warning(f"Skipping {nome} - No profile URL available.")

else:
    st.info("No contacts available to message yet. Please search for companies first.")
