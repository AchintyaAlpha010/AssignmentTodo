<h1>🚀 AI Daily Micro-Habit Predictor</h1>
This Flask web application uses a TensorFlow/Keras model to predict which daily micro-habits a user is most likely to skip. It provides personalized nudges on a dashboard to help users stay consistent and visualizes their historical performance. 📊


<h1>✨ Features</h1>
🤖 AI-Powered Predictions: An LSTM-based neural network analyzes your recent history to calculate a daily "skip risk" percentage for each habit.

💬 Dynamic Nudges: The dashboard displays personalized messages based on the predicted risk, encouraging you to focus on habits you're most likely to forget.

📈 Historical Analytics: Visualize your progress with charts showing weekly completion rates, risk trends over time, and performance by time of day (morning, afternoon, night).

🛠️ Full CRUD Functionality: Log daily habit completions, add new custom habits, and view your history.

📥 Data Export: Download your entire habit history as a CSV file.


<h1>🛠️ Tech Stack</h1>
🔙 Backend: Python, Flask

🧠 Machine Learning: TensorFlow/Keras

💾 Database: SQLite

🎨 Frontend: Tailwind CSS, Chart.js

☁️ Deployment: Vercel



<h1>💻 Local Setup and Installation</h1>
Follow these steps to get the application running on your local machine. 🖥️


1. 📋 Clone the Repository
bash
git clone <your-repository-url>
cd flask-habit-ai

2. 🐍 Create a Python Virtual Environment
It's highly recommended to use a virtual environment to manage project dependencies. 🔒

bash
# For Windows
python -m venv venv
venv\Scripts\activate

# For macOS/Linux
python3 -m venv venv
source venv/bin/activate

3. 📦 Install Dependencies
Install all the required Python libraries from the requirements.txt file. 📚

bash
pip install -r requirements.txt

4. 🗄️ Initialize the Database
Run the data_prep.py script to create the habits.db file and fill it with synthetic sample data. 🎯

bash
python data_prep.py
This will create the data/habits.db file. ✅


5. 🧠 Train the AI Model
Run the train_local.py script to preprocess the data from the database, train the neural network, and save the model file. 🎓

bash
python train_local.py
This will create the models/habit_model.h5 file. ✅


6. 🚀 Run the Flask Application
Now you can start the Flask server. 🌐

bash
flask run
Open your web browser and navigate to http://127.0.0.1:5000 to see the application live. ✅


<h1>☁️ Deployment to Vercel</h1>
This application is configured for easy deployment on Vercel. 🚀


📤 Push to GitHub: Make sure your entire project, including the vercel.json and requirements.txt files, is pushed to a GitHub repository.


🔗 Import Project on Vercel:

Log in to your Vercel account with GitHub.

Click "Add New... > Project".

Select your project's GitHub repository.


🚀 Deploy: Vercel will automatically detect the settings in vercel.json and deploy the application. No additional configuration is needed. Your site will be live in a few minutes. ⚡
