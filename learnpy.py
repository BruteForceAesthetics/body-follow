import cv2
from ultralytics import YOLO

model = YOLO("yolo11n.pt")
print(model.names)
cap = cv2.VideoCapture(0)
if cap.isOpened():
    dead_zone = 30
    while True:
        ret, frame = cap.read()
        #如果只有一个参数会怎么样
        if not ret:
            #视频资源打开不代表有图像，我猜测可能会是摄像头资源被占用，或者格式不对，所以要双重判断
            print("do not get the first photo")
            break
        frame = cv2.flip(frame, 1)
        results = model.predict(frame, classes=[0], conf=0.5, verbose=False)
        boxes = results[0].boxes.xywh.tolist()
        height, width, channels = frame.shape
        cv2.line(frame, (width//2, 0), (width//2,height - 1),(0,255,255), 2)
        cv2.line(frame, (width//2-dead_zone,0),(width//2-dead_zone,height-1),(0,255,0),2 )
        cv2.line(frame, (width//2+dead_zone,0),(width//2+dead_zone,height-1),(0,255,0),2 )
        if len(boxes) == 0:
            cv2.putText(frame,"no person",(20,20),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        else:
            x,y,w,h = boxes[0]
            x = round(x)
            y = round(y)
            w = round(w)
            h = round(h)
            print(x,y,w,h)
        #print(results[0].boxes)
            #(行列) 480 X 640
            dx = x - width//2
            box2 = results[0].boxes.xyxy.tolist()
            x1,y1,x2,y2 = box2[0]
            cv2.rectangle(frame,(round(x1),round(y1)),(round(x2),round(y2)),(0,255,0),2)
            #也可以左上(x-w/2,y+h/2)右下同理
            cv2.line(frame,(x, y),(width//2,y),(255,0,0),2)
            cv2.circle(frame, (x,y), 5, (0, 0, 255), -1)
            if dx<-dead_zone:
                cv2.putText(frame, f"left \n dx: {dx}", (20,20), 
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            elif dx>dead_zone:
                cv2.putText(frame, f"right \n dx: {dx}", (20,20), 
                                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            else:
                cv2.putText(frame, f"center \n dx: {dx}", (20,20), 
                                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2) 
        cv2.imshow("Camera", frame)
        key = cv2.waitKey(1)
        if key == ord('q'):
            break
    cv2.destroyAllWindows()
    cap.release()
else:
    print("it do not work")
