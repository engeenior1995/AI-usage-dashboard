import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="AI Usage and Impact Dashboard", layout="wide")
st.title("AI Usage and Impact Dashboard")

# 1. Load the dataset from the project folder.
file_name = "AI_Usage_and_Impact_on_Students_and_Professionals.csv"

try:
    df = pd.read_csv(file_name)
except FileNotFoundError:
    st.error(f"Place {file_name} next to app.py and run Streamlit from that folder.")
    st.stop()
except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError):
    st.error("The dataset could not be read. Check that it is a valid CSV file.")
    st.stop()

numeric_labels = {
    "AI_Usage_Hours_Per_Day": "Daily AI Usage (Hours)",
    "Productivity_Score": "Productivity Score",
    "Satisfaction_Score": "Satisfaction Score",
    "Time_Saved_Hours_Per_Week": "Weekly Time Saved (Hours)",
}

required_columns = {"User_Type", "AI_Tool", "Would_Recommend", *numeric_labels}
missing_columns = sorted(required_columns.difference(df.columns))

if missing_columns:
    st.error(f"Missing required columns: {', '.join(missing_columns)}")
    st.stop()

if df.empty:
    st.info("The dataset has no records to display.")
    st.stop()

# 2. Remove exact duplicate rows and standardize category labels.
clean_df = df.drop_duplicates().copy()
duplicates_removed = len(df) - len(clean_df)

tool_names = {
    "chatgpt": "ChatGPT",
    "chat gpt": "ChatGPT",
    "gemini": "Google Gemini",
    "google gemini": "Google Gemini",
    "copilot": "Microsoft Copilot",
    "microsoft copilot": "Microsoft Copilot",
    "claude": "Claude",
}

tool_labels = clean_df["AI_Tool"].astype("string").str.strip().replace("", pd.NA)
clean_df["AI_Tool"] = tool_labels.str.lower().map(tool_names).fillna(tool_labels)

clean_df["User_Type"] = (
    clean_df["User_Type"].astype("string").str.strip().replace("", pd.NA)
)
clean_df["Would_Recommend"] = (
    clean_df["Would_Recommend"]
    .astype("string")
    .str.strip()
    .str.capitalize()
    .replace("", pd.NA)
)

# Remove hour suffixes before converting duration columns to numbers.
duration_columns = [
    "AI_Usage_Hours_Per_Day",
    "Time_Saved_Hours_Per_Week",
]

for column in duration_columns:
    clean_df[column] = (
        clean_df[column]
        .astype("string")
        .str.strip()
        .str.replace(r"\s*(?:hours?|hrs?)\s*$", "", case=False, regex=True)
    )

for column in numeric_labels:
    clean_df[column] = pd.to_numeric(clean_df[column], errors="coerce")

# 3. Filter the dashboard by user type.
user_types = sorted(clean_df["User_Type"].dropna().unique().tolist())
selected_type = st.sidebar.selectbox("User Type", ["All", *user_types])

filtered_df = clean_df
if selected_type != "All":
    filtered_df = clean_df.loc[clean_df["User_Type"] == selected_type]

# 4. Calculate summary metrics from the selected rows.
average_usage = filtered_df["AI_Usage_Hours_Per_Day"].mean()
average_productivity = filtered_df["Productivity_Score"].mean()
average_time_saved = filtered_df["Time_Saved_Hours_Per_Week"].mean()

records_col, usage_col, productivity_col, time_col = st.columns(4)

records_col.metric("Matching Records", len(filtered_df))
usage_col.metric(
    "Average Daily AI Usage",
    f"{average_usage:.2f} h" if pd.notna(average_usage) else "No data",
)
productivity_col.metric(
    "Average Productivity Score",
    f"{average_productivity:.2f}" if pd.notna(average_productivity) else "No data",
)
time_col.metric(
    "Average Weekly Time Saved",
    f"{average_time_saved:.2f} h" if pd.notna(average_time_saved) else "No data",
)

usage_tab, impact_tab, data_tab = st.tabs(["Usage", "Impact", "Data"])
chart_labels = {**numeric_labels, "User_Type": "User Type"}

with usage_tab:
    usage_data = filtered_df.dropna(subset=["AI_Usage_Hours_Per_Day"])

    left, right = st.columns(2)

    with left:
        st.subheader("Top 5 Reported AI Tools")

        # Count tool mentions after standardizing tool names.
        tool_counts = (
            filtered_df["AI_Tool"]
            .value_counts()
            .head(5)
            .rename_axis("AI Tool")
            .reset_index(name="Records")
        )

        if tool_counts.empty:
            st.info("No AI tools were reported for this selection.")
        else:
            fig = px.bar(tool_counts, x="AI Tool", y="Records", text_auto=True)
            st.plotly_chart(fig)

    with right:
        st.subheader("Daily AI Usage Distribution")

        if usage_data.empty:
            st.info("No daily usage hours are available for this selection.")
        else:
            fig = px.histogram(
                usage_data,
                x="AI_Usage_Hours_Per_Day",
                nbins=20,
                labels=chart_labels,
            )
            fig.update_yaxes(title_text="Records")
            st.plotly_chart(fig)

    left, right = st.columns(2)

    with left:
        st.subheader("Would Users Recommend AI?")

        recommendations = (
            filtered_df["Would_Recommend"]
            .value_counts()
            .rename_axis("Response")
            .reset_index(name="Records")
        )

        if recommendations.empty:
            st.info("No recommendation responses are available for this selection.")
        else:
            fig = px.pie(recommendations, names="Response", values="Records")
            st.plotly_chart(fig)
            st.caption(f"Responses included: {recommendations['Records'].sum()}")

    with right:
        st.subheader("Daily AI Usage by User Type")
        box_data = usage_data.dropna(subset=["User_Type"])

        if box_data.empty:
            st.info("No daily usage hours with a user type are available.")
        else:
            fig = px.box(
                box_data,
                x="User_Type",
                y="AI_Usage_Hours_Per_Day",
                color="User_Type",
                labels=chart_labels,
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig)

with impact_tab:
    left, right = st.columns(2)

    with left:
        st.subheader("AI Usage vs. Productivity")

        # Include only records with values for both scatter plot axes.
        scatter_data = filtered_df.dropna(
            subset=["AI_Usage_Hours_Per_Day", "Productivity_Score"]
        )

        if scatter_data.empty:
            st.info("No records have both daily usage and productivity values.")
        else:
            fig = px.scatter(
                scatter_data.assign(
                    User_Type=scatter_data["User_Type"].fillna("Unknown")
                ),
                x="AI_Usage_Hours_Per_Day",
                y="Productivity_Score",
                color="User_Type",
                labels=chart_labels,
                opacity=0.65,
            )
            st.plotly_chart(fig)
            st.caption(f"Records with both values present: {len(scatter_data)}")

    with right:
        st.subheader("Correlation Heatmap")

        # Calculate Pearson correlations using available values for each pair.
        correlations = (
            filtered_df[list(numeric_labels)]
            .rename(columns=numeric_labels)
            .corr(method="pearson", min_periods=3)
        )

        if correlations.isna().all().all():
            st.info("There is not enough data to calculate correlations.")
        else:
            fig = px.imshow(
                correlations,
                text_auto=".2f",
                color_continuous_scale="RdBu_r",
                zmin=-1,
                zmax=1,
                aspect="auto",
                labels={"color": "Pearson correlation"},
            )
            st.plotly_chart(fig)
            st.caption("The record count can vary for each pair because of missing values.")

with data_tab:
    with st.expander("Original Dataset Preview"):
        st.write(f"Rows: {len(df)} | Columns: {df.shape[1]}")
        st.dataframe(df.head(), hide_index=True)

    st.caption(f"Exact duplicate rows removed from analysis: {duplicates_removed}")
    st.subheader("Filtered Records")
    st.dataframe(filtered_df, hide_index=True)

    st.download_button(
        "Download Filtered CSV",
        data=filtered_df.to_csv(index=False).encode("utf-8"),
        file_name="filtered_ai_usage.csv",
        mime="text/csv",
    )