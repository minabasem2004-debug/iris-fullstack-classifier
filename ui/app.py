import os
import requests
import streamlit as st

from db import init_db, log_prediction

API_URL = os.getenv("API_URL", "http://localhost:8000/predict")
SPECIES_MAP = {
    0: "setosa",
    1: "versicolor",
    2: "virginica",
}

st.set_page_config(page_title="Iris Species Predictor", page_icon="🌸")
st.title("Iris Species Predictor")
st.write("Enter the four Iris measurements and send them to the FastAPI `/predict` endpoint.")


@st.cache_resource
def setup_database() -> bool:
    return init_db()


db_ready = setup_database()

col1, col2 = st.columns(2)

with col1:
    sepal_length = st.number_input(
        "Sepal length (cm) [0]", min_value=0.0, max_value=15.0, value=5.1, step=0.1
    )
    sepal_width = st.number_input(
        "Sepal width (cm) [1]", min_value=0.0, max_value=15.0, value=3.5, step=0.1
    )

with col2:
    petal_length = st.number_input(
        "Petal length (cm) [2]", min_value=0.0, max_value=15.0, value=1.4, step=0.1
    )
    petal_width = st.number_input(
        "Petal width (cm) [3]", min_value=0.0, max_value=15.0, value=0.2, step=0.1
    )

if st.button("Predict Species", type="primary"):
    feature_array = [
        float(sepal_length),
        float(sepal_width),
        float(petal_length),
        float(petal_width),
    ]
    payload = {"feature_array": feature_array}

    try:
        response = requests.post(API_URL, json=payload, timeout=10)
        response.raise_for_status()
        data = response.json()

        pred_dict = data.get("prediction", {}) if isinstance(data, dict) else {}
        raw_class_name = pred_dict.get("class_name")
        raw_class_id = pred_dict.get("class_id", pred_dict.get("class_id "))

        parsed_class_id: int | None = None
        if raw_class_id is not None:
            try:
                parsed_class_id = int(raw_class_id)
            except (ValueError, TypeError):
                parsed_class_id = None

        if raw_class_name:
            species = str(raw_class_name)
        elif parsed_class_id is not None:
            species = SPECIES_MAP.get(parsed_class_id, f"Class {parsed_class_id}")
        else:
            species = None

        if species:
            if parsed_class_id is not None:
                st.success(f"Predicted species: **{species}** (class ID: `{parsed_class_id}`)")
            else:
                st.success(f"Predicted species: **{species}**")

            if db_ready:
                try:
                    log_prediction(
                        features=feature_array,
                        class_id=parsed_class_id,
                        class_name=species,
                        api_url=API_URL,
                    )
                    st.caption("Saved prediction to Postgres.")
                except Exception as db_exc:
                    st.warning(f"Prediction succeeded, but failed to log to Postgres: {db_exc}")
            else:
                st.caption("Postgres logging skipped (`DATABASE_URL` not set or `psycopg` unavailable).")
        else:
            st.warning(f"Unexpected response structure: {data}")
    except requests.RequestException as exc:
        st.error(f"Error calling `{API_URL}`: {exc}")
    except ValueError:
        st.error("Received a non-JSON response from the prediction API.")