import sqlite3
import pandas as pd
import numpy as np
import os
from sklearn.model_selection import train_test_split
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, LSTM, Dense, Concatenate
from tensorflow.keras.utils import to_categorical


HABIT_CATEGORIES = ['drink water', 'stretch', 'walk', 'read', 'meditate', 'exercise', 'journal']
TIME_CATEGORIES = ['morning', 'afternoon', 'night']
SEQUENCE_LENGTH = 7

def get_db_connection():
    """Establishes a connection to the SQLite database file."""
    db_path = os.path.join('data', 'habits.db')
    conn = sqlite3.connect(db_path)
    return conn

def calculate_streak(series):
    """Calculates streak length for each day based on past completions."""
    streaks = []
    for i in range(len(series)):
        current_streak = 0
        
        for j in range(i - 1, -1, -1):
            if series.iloc[j] == 1:
                current_streak += 1
            else:
                break
        streaks.append(current_streak)
    return streaks

def preprocess_data():
    """Loads and preprocesses data from the database to create features for the model."""
    print("Loading data from database...")
    conn = get_db_connection()
    query = "SELECT l.*, h.habit_name FROM logs l JOIN habits h ON l.habit_id = h.id"
    df = pd.read_sql_query(query, conn)
    conn.close()

    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values(by=['user_id', 'habit_id', 'date']).reset_index(drop=True)
    
    print("Generating features (this may take a moment)...")
    
  
    df['streak'] = df.groupby(['user_id', 'habit_id'])['completed'].transform(calculate_streak)

    
    sequences = []
    for i in range(len(df)):
        
        past_completions = df['completed'][i-SEQUENCE_LENGTH:i].values
        
        padded_sequence = np.pad(past_completions, (SEQUENCE_LENGTH - len(past_completions), 0), 'constant')
        sequences.append(padded_sequence)
    df['sequence'] = sequences

    
    df['habit_encoded'] = df['habit_name'].apply(lambda x: to_categorical(HABIT_CATEGORIES.index(x) if x in HABIT_CATEGORIES else -1, num_classes=len(HABIT_CATEGORIES)))
    df['time_encoded'] = df['time_of_day'].apply(lambda x: to_categorical(TIME_CATEGORIES.index(x), num_classes=len(TIME_CATEGORIES)))

    
    y = (1 - df['completed']).values

    
    X_habit = np.array(df['habit_encoded'].tolist())
    X_time = np.array(df['time_encoded'].tolist())
    X_streak = df['streak'].values.reshape(-1, 1)
    X_seq = np.array(df['sequence'].tolist()).reshape(-1, SEQUENCE_LENGTH, 1)

    print("Data preprocessing complete.")
    return [X_habit, X_time, X_streak, X_seq], y

def build_model():
    """Builds and compiles the Keras functional model based on assignment notes."""
    print("Building model architecture...")
    
    
    habit_input = Input(shape=(len(HABIT_CATEGORIES),), name='habit_input')
    time_input = Input(shape=(len(TIME_CATEGORIES),), name='time_input')
    streak_input = Input(shape=(1,), name='streak_input')
    seq_input = Input(shape=(SEQUENCE_LENGTH, 1), name='sequence_input')
    
    
    lstm_out = LSTM(32)(seq_input)
    
    
    x = Concatenate()([habit_input, time_input, streak_input, lstm_out])
    
    
    x = Dense(64, activation='relu')(x)
    x = Dense(32, activation='relu')(x)
    
    
    output = Dense(1, activation='sigmoid', name='output')(x)
    
    model = Model(inputs=[habit_input, time_input, streak_input, seq_input], outputs=output)
    
    
    model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
    
    print("Model built and compiled successfully.")
    model.summary()
    return model

if __name__ == '__main__':
    
    X, y = preprocess_data()
    
    
    X_train, X_val, y_train, y_val = [], [], [], []
    for feature_array in X:
        x_tr, x_v, y_tr, y_v = train_test_split(feature_array, y, test_size=0.2, random_state=42)
        X_train.append(x_tr)
        X_val.append(x_v)
    y_train = y_tr
    y_val = y_v

    
    model = build_model()
    
   
    print("\n--- Starting Model Training ---")
    history = model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val),
        epochs=10, 
        batch_size=32,
        verbose=1
    )
    print("--- Model Training Complete ---\n")
    
    
    loss, accuracy = model.evaluate(X_val, y_val)
    print(f"Validation Accuracy: {accuracy*100:.2f}%")
    print(f"Validation Loss: {loss:.4f}")

    
    if not os.path.exists('models'):
        os.makedirs('models')
    model_path = os.path.join('models', 'habit_model.h5')
    model.save(model_path)
    print(f"\nModel saved successfully to {model_path}")