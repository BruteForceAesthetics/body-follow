import cv2

cap = cv2.VideoCapture(0)
if cap.isOpened():
    x = 0
    y = 200
    dead_zone = 30
    while True:
        x += 1
        ret, frame = cap.read()
        #如果只有一个参数会怎么样
        if not ret:
            #视频资源打开不代表有图像，我猜测可能会是摄像头资源被占用，或者格式不对，所以要双重判断
            print("do not get the first photo")
            break
        frame = cv2.flip(frame, 1)
        height, width, channels = frame.shape
        if x > width - 1 : x = 0
        #(行列) 480 X 640
        cv2.line(frame, (width//2, 0), (width//2,height - 1),(0,255,255), 2)
        dx = x - width//2
        cv2.line(frame,(x, y),(width//2,y),(255,0,0),2)
        cv2.line(frame, (width//2-dead_zone,0),(width//2-dead_zone,height-1),(0,255,0),2 )
        cv2.line(frame, (width//2+dead_zone,0),(width//2+dead_zone,height-1),(0,255,0),2 )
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
