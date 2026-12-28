from flask import Flask,render_template,request,redirect,url_for,session,flash
import sqlite3
import os
import base64
import cv2
import numpy as np
import dlib
import datetime
import smtplib
from email.mime.multipart import MIMEMultipart  
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
import smtplib
from mtcnn import MTCNN
from werkzeug.utils import secure_filename


from email.utils import formataddr
from gtts import gTTS
from playsound import playsound


app=Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-only-change-me")
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['PROCESSED_FOLDER'] = 'static/processed_videos'

# Ensure upload & processed directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)
database="new.db"
def createtable():
    conn=sqlite3.connect(database)
    cursor=conn.cursor()
    cursor.execute("create table if not exists criminal_list(id integer primary key autoincrement, criminal_name text, dob date ,case_name int unique, address text, id_number text, imagefile1 blob,imagefile2 blob,imagefile3 blob,imagefile4 blob,imagefile5 blob)")
    cursor.execute("create table if not exists accept_table1 (id integer primary key autoincrement, criminal_name text, dob date ,case_name text, address text, id_number text, imagefile1 blob,imagefile2 blob,imagefile3 blob,imagefile4 blob,imagefile5 blob)")
    cursor.execute('''create table if not exists table10(id integer primary key autoincrement, criminal_name text, dob date ,case_name text, address text, id_number text, location text,date DATE,criminal blob
                                      )''')
    cursor.execute('''create table if not exists table9 (id integer primary key autoincrement, criminal_name text, dob date ,case_name text, address text, id_number text,  location text,date DATE)''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL)''')

    cursor.execute("CREATE TABLE IF NOT EXISTS detections (id INTEGER PRIMARY KEY, name TEXT, uploader TEXT, timestamp TEXT)")
    #cursor.execute("INSERT INTO detections (name, uploader, timestamp) VALUES (?, ?, ?)", (person_name, uploader, timestamp))
    #print("finish")
    conn.commit()
    conn.close()

createtable()



@app.route('/')
@app.route('/index')
def index():
    return render_template('login.html')

@app.route('/back')
def back():
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        with sqlite3.connect(database) as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)", 
                               (username, email, password))
                conn.commit()
                flash("Registration successful! Please login.", "success")
                return redirect(url_for('login'))
            except sqlite3.IntegrityError:
                flash("Username or Email already exists!", "danger")
    return render_template('register.html')

# Login Route
@app.route('/login', methods=['GET', 'POST'])
def login():
    global username
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        with sqlite3.connect(database) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
            user = cursor.fetchone()
            if user:
                session['username'] = username
                flash("Login successful!", "success")
                return render_template('index.html')
            else:
                flash("Invalid username or password!", "danger")
    return render_template('login.html')


@app.route('/criminal_details', methods=["GET", "POST"])
def criminal_details():
    if request.method == "POST":
        criminal_name = request.form['criminal_name']
        dob = request.form['date']
        case_no = request.form['casename']
        criminal_address = request.form['address']
        id_number = request.form['id_number']
        imagefile1 = request.files['image1']
        blobdata1 = imagefile1.read()
        imagefile2 = request.files['image2']
        blobdata2 = imagefile2.read()
        imagefile3 = request.files['image3']
        blobdata3 = imagefile3.read()
        imagefile4 = request.files['image4']
        blobdata4 = imagefile4.read()
        imagefile5 = request.files['image5']
        blobdata5 = imagefile5.read()
        con = sqlite3.connect(database)
        cur = con.cursor()
        cur.execute("INSERT INTO criminal_list (criminal_name, dob, case_name, address, id_number, imagefile1, imagefile2, imagefile3, imagefile4, imagefile5) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (criminal_name, dob, case_no, criminal_address, id_number, blobdata1, blobdata2, blobdata3, blobdata4, blobdata5))
        con.commit()
        
        folder_path = os.path.join('image_folder', case_no)
        os.makedirs(folder_path, exist_ok=True)
        #print(folder_path)
        
        for i in range(1, 5):
            blobdata = locals()[f'blobdata{i}']
            image_path = os.path.join(folder_path, f'{case_no}_{i}.jpg')
            
            with open(image_path, 'wb') as image_file:
                image_file.write(blobdata)
                #print("success")

        return render_template('index.html')

    return render_template('criminal_details.html')

def get_criminal_info(criminal_id):
    #print('id',criminal_id)
    a=str(criminal_id)
    conn = sqlite3.connect(database)  # Replace with your database name
    cur = conn.cursor()
    cur.execute("SELECT * FROM criminal_list WHERE case_name = ?", (a,))

    data = cur.fetchone()
    #print(data)
    conn.close()
    return data



detector_mtcnn = MTCNN()
predictor = dlib.shape_predictor("shape_predictor_68_face_landmarks.dat")
face_recognizer = dlib.face_recognition_model_v1("dlib_face_recognition_resnet_model_v1.dat")

# Load training data (encodings and labels)
training_data_folder = 'image_folder'
face_encodings = []
labels = []

for person_name in os.listdir(training_data_folder):
    person_folder = os.path.join(training_data_folder, person_name)
    if os.path.isdir(person_folder):
        person_id = int(person_name.replace('person', ''))
        for filename in os.listdir(person_folder):
            if filename.endswith(('.jpg', '.jpeg', '.png')):
                img_path = os.path.join(person_folder, filename)
                image = cv2.imread(img_path)
                detections = detector_mtcnn.detect_faces(image)
                for det in detections:
                    x, y, w, h = det['box']
                    x, y = abs(x), abs(y)
                    face_crop = image[y:y+h, x:x+w]
                    face_crop = cv2.resize(face_crop, (150, 150))
                    gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
                    rect = dlib.rectangle(0, 0, 150, 150)
                    shape = predictor(gray, rect)
                    encoding = face_recognizer.compute_face_descriptor(face_crop, shape)
                    face_encodings.append(encoding)
                    labels.append(person_id)

labels = np.array(labels)
face_encodings = np.array(face_encodings)

def save_to_db(person_name, uploader, timestamp):
    """Store detected person info in SQLite"""
    conn = sqlite3.connect(database)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO detections (name, uploader, timestamp) VALUES (?, ?, ?)", (person_name, uploader, timestamp))
    conn.commit()
    conn.close()

def process_video(video_path):
    """Process video frame-by-frame for face detection"""
    cap = cv2.VideoCapture(video_path)
    frame_count = 0
    detected_faces = []

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')  
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    output_video_path = os.path.join(app.config['PROCESSED_FOLDER'], "output.mp4")
    out = cv2.VideoWriter(output_video_path, fourcc, fps, (frame_width, frame_height))

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1
        if frame_count % 5 != 0:  
            out.write(frame)
            continue

        detections = detector_mtcnn.detect_faces(frame)

        if not detections:
            out.write(frame)
            continue  

        for det in detections:
            x, y, w, h = det['box']
            x, y = abs(x), abs(y)
            face_crop = frame[y:y+h, x:x+w]
            face_crop = cv2.resize(face_crop, (150, 150))

            gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
            rect = dlib.rectangle(0, 0, 150, 150)
            shape = predictor(gray, rect)
            face_encoding = np.array(face_recognizer.compute_face_descriptor(face_crop, shape))

            distances = np.linalg.norm(face_encodings - face_encoding, axis=1)
            min_distance_idx = np.argmin(distances)
            min_distance = distances[min_distance_idx]

            if min_distance < 0.5:
                label = labels[min_distance_idx]
            else:
                label = "Unknown"

            import datetime
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            detected_faces.append((label, timestamp))

            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, str(label), (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

        out.write(frame)

    cap.release()
    out.release()  
    return detected_faces, output_video_path

@app.route('/image_s', methods=['GET','POST'])
def image_s():
    if request.method == 'POST':
        file = request.files['image']
        if not file:
            return 'No file uploaded.', 400

        # Read image
        file_path = 'static/uploaded_image.jpg'
        file.save(file_path)
        test_image = cv2.imread(file_path)

        # Detect faces
        detections = detector_mtcnn.detect_faces(test_image)

        for det in detections:
            x, y, w, h = det['box']
            x, y = abs(x), abs(y)
            face_crop = test_image[y:y+h, x:x+w]
            face_crop = cv2.resize(face_crop, (150, 150))
            gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
            rect = dlib.rectangle(0, 0, 150, 150)
            shape = predictor(gray, rect)
            face_encoding = face_recognizer.compute_face_descriptor(face_crop, shape)
            print(face_encoding)

            distances = np.linalg.norm(face_encodings - face_encoding, axis=1)
            min_distance_idx = np.argmin(distances)
            min_distance = distances[min_distance_idx]

            if min_distance < 0.5:
                label = labels[min_distance_idx]
                display_text = f'Case No: {label}'
                print(display_text)
                criminal_info = get_criminal_info(label)
            else:
                label = "Unknown"
                display_text = "Unknown"
                criminal_info = None

            # Draw results on the image
            cv2.rectangle(test_image, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(test_image, display_text, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

        # Save output image
        output_path = 'static/output_image.jpg'
        cv2.imwrite(output_path, test_image)

        # Return HTML page with image
        return render_template('result.html', image_path=output_path, criminal_info=criminal_info, label=label)

    return render_template('image.html')


@app.route('/upload_video', methods=['GET', 'POST'])
def upload_video():
    if request.method == 'POST':
        if 'video' not in request.files:
            flash("No video uploaded!", "danger")
            return redirect(request.url)

        file = request.files['video']
        if file.filename == '':
            flash("No selected file!", "danger")
            return redirect(request.url)

        filename = secure_filename(file.filename)
        video_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(video_path)

        detected_faces, processed_video_path = process_video(video_path)
        

        detected_names = set(name for name, _ in detected_faces if name != "Unknown")

        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if detected_names:
            print(detected_names)
            criminal_info = get_criminal_info(detected_names)
            # Join names as comma-separated string
            result_text = "Detected: " + ", ".join([str(name) for name in detected_names])
            for name in detected_names:
                criminal_info = get_criminal_info(name)

        else:
            result_text = "No criminals found in this video"
            criminal_info = None

        # Save single line summary to database
        save_to_db(result_text, username, timestamp)

        return render_template("result_video.html", video_path=processed_video_path, criminal_info=criminal_info)

    return render_template("upload_video.html")

@app.route('/details',methods=['GET', 'POST'])
def details():
    return render_template('details.html')


def get_all_detections():
    conn = sqlite3.connect(database)  # Replace with your DB name
    cursor = conn.cursor()
    
    # Fetch all records from detections table
    cursor.execute("SELECT id, name, uploader, timestamp FROM detections ORDER BY timestamp DESC")
    data = cursor.fetchall()
    
    conn.close()
    return data

@app.route('/view_detections',methods=['GET', 'POST'])
def view_detections():
    detections = get_all_detections()
    return render_template('view_detections.html', detections=detections)


@app.route('/view_pa', methods=["GET","POST"])
def view_pa():
    con=sqlite3.connect(database)
    cur=con.cursor()
    cur.execute("select * from criminal_list")
    results = cur.fetchall()
    con.commit()
    return render_template('view_pa.html', results=results)

@app.template_filter('b64encode')
def base64_encode(data):
    return base64.b64encode(data).decode('utf-8')

def send_aler(data_de):
             con=sqlite3.connect(database)
             cursor=con.cursor()
             print()
             cursor.execute("SELECT criminal_name, dob, case_name, address, id_number,location,date FROM table9 WHERE case_name = ? ORDER BY id DESC LIMIT 1", (data_de,))
             data1 = cursor.fetchone()
             #print(len(data1))
             #print(data1)
             image_folder=f"new/{data1[2]}.jpg"
             image_data = cv2.imread(image_folder)
             image_bytes = cv2.imencode(f'{data1[2]}.jpg', image_data)[1].tobytes()
             data_to_insert1 = data1 + (image_bytes,)
             cursor.execute('INSERT  INTO table10 (criminal_name, dob, case_name, address, id_number,location,date, criminal)  VALUES (?,?, ?, ?, ?, ?, ?, ?)',data_to_insert1)
             smtp_server = 'smtp.example.com'
             smtp_port = 587
             email = os.environ["ALERT_RECIPIENT_ADDRESS"]
             sender_email = os.environ["ALERT_EMAIL_ADDRESS"]
             sender_password = os.environ["ALERT_EMAIL_PASSWORD"]
             receiver_email =email
             host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
             mmail = os.environ["ALERT_EMAIL_ADDRESS"]
             hmail = email
             sender_name= "Control Room"
             receiver_name="police station"
             msg = MIMEMultipart()
             subject = "found the criminal "
             text = f"We found the  one criminal  \nCriminal Name: {data1[0]}\nCamera Location: {data1[5]}\nTime: {data1[6]}\nCase No: {data1[2]}\nDOB: {data1[1]}\nAddress: {data1[4]}\nID: {data1[1]}"
##             msg = MIMEText(text, 'plain')
             msg.attach(MIMEText(text, 'plain'))
             image_attachment = MIMEImage(image_bytes, name=f'{data1[2]}.jpg')
             msg.attach(image_attachment)
             msg['To'] = formataddr((receiver_name, hmail))
             msg['From'] = formataddr((sender_name, mmail))
             msg['Subject'] = 'Respected station inspector ' 
             server = smtplib.SMTP(host, 587)
             server.ehlo()
             server.starttls()
             password = os.environ["ALERT_EMAIL_PASSWORD"]
             server.login(mmail, password)
             server.sendmail(mmail, [hmail], msg.as_string())
             server.quit()
             send="send"
             #print(send)
             con.commit()
             cursor.close()
             con.close()

def speak(text):
    try:
        # Generate the voice message
        tts = gTTS(text=text, lang='en')
        voice_path = "voice_output.mp3"
        tts.save(voice_path)
        
        # Play the voice message
        playsound(voice_path)
        os.remove(voice_path)  # Delete after playing to save space
    except Exception as e:
        print(f"Error playing voice: {e}")

a=[]
def recognize_faces():
    detector = dlib.get_frontal_face_detector()
    predictor = dlib.shape_predictor("shape_predictor_68_face_landmarks.dat")
    face_recognizer = dlib.face_recognition_model_v1("dlib_face_recognition_resnet_model_v1.dat")
    face_encodings = []
    labels = []

    training_data_folder = 'image_folder'
    for person_name in os.listdir(training_data_folder):
        person_folder = os.path.join(training_data_folder, person_name)
        if os.path.isdir(person_folder):
            person_id = int(person_name.replace('person', ''))          
            for filename in os.listdir(person_folder):
                if filename.endswith(('.jpg', '.jpeg', '.png')):
                    image_path = os.path.join(person_folder, filename)
                    image = cv2.imread(image_path)
                    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                    faces = detector(gray)

                    for face in faces:
                        shape = predictor(gray, face)
                        face_encoding = face_recognizer.compute_face_descriptor(image, shape)
                        face_encodings.append(face_encoding)
                        labels.append(person_id)
    labels = np.array(labels)
    face_encodings = np.array(face_encodings)

    #print("train")

    cap = cv2.VideoCapture(0)
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = detector(gray)
        #print("finish")

        for face in faces:
            shape = predictor(gray, face)
            face_encoding = face_recognizer.compute_face_descriptor(frame, shape)
            distances = np.linalg.norm(face_encodings - face_encoding, axis=1)
            min_distance_idx = np.argmin(distances)
            min_distance = distances[min_distance_idx]
            #print(min_distance)

            if min_distance < 0.5:
                label = labels[min_distance_idx]
                #print(label)
                speak(f"ID number {label} recognized at camera one")
                imagefolder=f"new/{label}.jpg"
                image = cv2.imwrite(imagefolder, frame)


            else:
                label = ""

            x, y, w, h = face.left(), face.top(), face.width(), face.height()
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, f'ID no {label}', (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
            con=sqlite3.connect(database)
            cursor=con.cursor()
            cursor.execute("SELECT case_name  FROM criminal_list ")
            data=cursor.fetchall()
            #print(data,label)
            if label in data:
                print(label)
                label1=int(label)
                a.append(label1)
                #print("labl==",a)
                cursor.execute("SELECT criminal_name, dob, case_name, address, id_number   FROM criminal_list where case_name= ?",( label1,))
                data1=cursor.fetchone()
                #print(data1,"data")
                location="chennai"
                currentdate =datetime.datetime.now()
                #print(currentdate)
                data_to_insert = data1 + (location , currentdate,)
                
                cursor.execute('INSERT  INTO table9 ( criminal_name, dob, case_name, address, id_number, location, date)  VALUES (?,?, ?, ?,?, ?,?)',data_to_insert)
                con.commit()
                cursor.close()
                con.close()
                data_det = a[-1]
                send_aler(data_det)
        cv2.imshow('Face Recognition', frame)
        #print(a[-1])
        if cv2.waitKey(1) & 0xFF == ord('q'):
             #print("q")#             
             break

    cap.release()
    cv2.destroyAllWindows()


@app.route('/track', methods=['GET'])
def track():
    return render_template('track.html')

@app.route('/tracking', methods=['POST'])
def tracking():
    if request.method == 'POST':       
            recognize_faces()
            return render_template('index.html')
    return render_template('track.html')



@app.route('/update', methods=["GET","POST"])
def update():
    con=sqlite3.connect(database)
    cursor=con.cursor()
    cursor.execute("SELECT * FROM table10")
    data = cursor.fetchall()
    return render_template('update.html', result=data)





if __name__=="__main__":
    app.run(port=500,debug=False)





