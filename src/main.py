#region config
from vex import *
import math
import time
brain = Brain()

leftFront = Motor(Ports.PORT18, GearSetting.RATIO_6_1, True)
leftBack = Motor(Ports.PORT15, GearSetting.RATIO_6_1, True) 
leftSide = MotorGroup(leftFront, leftBack)

rightFront = Motor(Ports.PORT4, GearSetting.RATIO_6_1, False)
rightBack = Motor(Ports.PORT3, GearSetting.RATIO_6_1, False)
rightSide = MotorGroup(rightFront, rightBack)

inertial = Inertial(Ports.PORT14)
drivetrain = SmartDrive(leftSide, rightSide, inertial, 299.24, 320, 40, MM, 1.6666666666666667)

controller = Controller(PRIMARY)

intake = Motor(Ports.PORT7, GearSetting.RATIO_6_1, True)
claw = Motor(Ports.PORT20, GearSetting.RATIO_18_1, False)

liftLeft = Motor(Ports.PORT6, GearSetting.RATIO_36_1, False)
liftRight = Motor(Ports.PORT16, GearSetting.RATIO_36_1, True)
lift = MotorGroup(liftLeft, liftRight)

sideRoller = Motor(Ports.PORT9, GearSetting.RATIO_18_1, True)
optical = Optical(Ports.PORT8)

clawPneumatic = DigitalOut(brain.three_wire_port.c)
stopper = DigitalOut(brain.three_wire_port.f)

rotationLeft = Rotation(Ports.PORT13, True)
rotationRight = Rotation(Ports.PORT10, True)
#endregion


redAlliance = True
startingLeft = False

claw_toggle = False
clawPneumaticOn = False
stopperOn = False
intake_spinning = False
claw_spinning = False
readyLiftOn = False
#endregion

def Clamp(value, lo, hi):
    if value < lo:
        return lo
    if value > hi:
        return hi
    return value

#region ===THREADS===
def temperature_thread():
    overheating = False
    while True:
        if not overheating:
            brain.screen.set_fill_color(Color.RED)
        else:
            brain.screen.set_fill_color(Color.BLACK)            
        brain.screen.clear_screen()
        brain.screen.set_font(FontType.MONO15)
        brain.screen.set_pen_color(Color.WHITE)
        
        brain.screen.set_cursor(1,1)
        brain.screen.print("Left Front: " + str(leftFront.temperature()) + "°C")
        brain.screen.set_cursor(2,1)
        brain.screen.print("Left Back: " + str(leftBack.temperature()) + "°C")
        brain.screen.set_cursor(3,1)
        brain.screen.print("Right Front: " + str(rightFront.temperature()) + "°C")
        brain.screen.set_cursor(4,1)
        brain.screen.print("Right Back: " + str(rightBack.temperature()) + "°C")
        brain.screen.set_cursor(5,1)
        brain.screen.print("Lift Left: " + str(liftLeft.temperature()) + "°C")
        brain.screen.set_cursor(6,1)
        brain.screen.print("Lift Right: " + str(liftRight.temperature()) + "°C")
        brain.screen.set_cursor(7,1)
        brain.screen.print("Intake: " + str(intake.temperature()) + "°C")
        brain.screen.set_cursor(8,1)
        brain.screen.print("Claw: " + str(claw.temperature()) + "°C")
        brain.screen.set_cursor(9,1)
        brain.screen.print("Side Roller: " + str(sideRoller.temperature()) + "°C")

        if (liftLeft.temperature() >= 45 or 
            liftRight.temperature() >= 45 or 
            intake.temperature() >= 45 or 
            leftFront.temperature() >= 45 or
            leftBack.temperature() >= 45 or
            rightBack.temperature() >= 45 or
            rightFront.temperature() >= 45 or
            sideRoller.temperature() >= 45 or
            claw.temperature() >= 45):
            
            overheating = True
            controller.rumble("---")
            wait(2, SECONDS) 
        else:
            overheating = False
            wait(500, MSEC)

#region ===CONTROLS & DRIVETRAIN===
def RollerClaw():
        global claw_toggle
        claw_toggle = not claw_toggle

def RollerClaw2(value):
    global claw_toggle
    claw_toggle = value

def ClawPneumatic():
    global clawPneumaticOn
    clawPneumatic.set(not clawPneumaticOn)
    clawPneumaticOn = not clawPneumaticOn
    
def ClawPneumatic2(value):
    global clawPneumaticOn
    clawPneumaticOn = value
    clawPneumatic.set(value)

def Stopper():
    global stopperOn
    stopper.set(not stopperOn)
    stopperOn = not stopperOn

def Stopper2(value):
    global stopperOn
    stopperOn = value
    stopper.set(value)

def CorrectColour(value):
    global redAlliance
    if redAlliance and -25 <= value <= 25:
        return True 
    elif not redAlliance and 200 <= value <= 250:
        return True
    return False

def ExpoDriveCurve(inputVelocity):
    return abs(inputVelocity) * inputVelocity / 100.0

def Arcade():
    if inertial.is_calibrating():
        leftSide.stop()
        rightSide.stop()
        while inertial.is_calibrating():
            sleep(25, MSEC)
    
    forwardVelocity = Clamp(ExpoDriveCurve(controller.axis3.position()), -100.0, 100.0)
    turnVelocity = Clamp(ExpoDriveCurve(controller.axis1.position()), -100.0, 100.0)
    
    if abs(forwardVelocity) < 5:
        forwardVelocity = 0
    if abs(turnVelocity) < 5:
        turnVelocity = 0

    # If joysticks are near zero, reset PD and stop
    if (forwardVelocity == 0 and turnVelocity == 0):
        # previousOutputLeft = 0
        # previousOutputRight = 0

        leftSide.stop()
        rightSide.stop()
        return

    outputLeft = forwardVelocity + turnVelocity
    outputRight = forwardVelocity - turnVelocity

    leftSide.spin(FORWARD, outputLeft, PERCENT)
    rightSide.spin(FORWARD, outputRight, PERCENT)

def Curvature():
    forwardVelocity = Clamp(ExpoDriveCurve(controller.axis3.position()), -100, 100)
    turnVelocity = Clamp(ExpoDriveCurve(controller.axis1.position()), -100, 100)

    if abs(forwardVelocity) < 5:
        forwardVelocity = 0
    if abs(turnVelocity) < 5:
        turnVelocity = 0

    if (forwardVelocity == 0):
        Arcade()
        return

    # If joysticks are near zero, reset PD and stop
    if (forwardVelocity == 0 and turnVelocity == 0):
        # previousOutputLeft = 0
        # previousOutputRight = 0

        leftSide.stop()
        rightSide.stop()
        return
    
    outputLeft = forwardVelocity + (abs(forwardVelocity) * turnVelocity / 100.0)
    outputRight = forwardVelocity - (abs(forwardVelocity) * turnVelocity / 100.0)

    # desaturate output
    maxOutput = max(abs(outputLeft), abs(outputRight)) / 100
    if (maxOutput > 1):
        outputLeft /= maxOutput
        outputRight /= maxOutput
    leftSide.spin(FORWARD, outputLeft, PERCENT)
    rightSide.spin(FORWARD, outputRight, PERCENT)

def LiftInitialise():
    rotationLeft.set_position(0, DEGREES)
    rotationRight.set_position(0, DEGREES)

def Lift(direction):
    global intake_spinning, clawPneumaticOn
    if direction != FORWARD and direction != REVERSE:
        raise ValueError("direction must be FORWARD or REVERSE")
    
    if direction == REVERSE and not intake_spinning:
        Stopper2(clawPneumaticOn)

    leftPosition = rotationLeft.position(DEGREES)
    rightPosition = rotationRight.position(DEGREES)
    difference = leftPosition - rightPosition


    leftSpeed = 100
    rightSpeed = 100

    if difference > 5:
        leftSpeed = 90       # left motor is ahead
    elif difference < -5:
        rightSpeed = 90      # right motor is ahead

    if ((leftPosition < -100 and direction == REVERSE)
    or (leftPosition > 300 and direction == FORWARD)
    or (rightPosition < -100 and direction == REVERSE)
    or (rightPosition > 300 and direction == FORWARD)):
        if not (leftSpeed < 40 or rightSpeed < 40):
            leftSpeed -= 40
            rightSpeed -= 40
        if ((rotationLeft.position(DEGREES) < -140 and direction == REVERSE) 
        or (rotationRight.position(DEGREES) < -140 and direction == REVERSE)
        or (rotationLeft.position(DEGREES) > 340 and direction == FORWARD)
        or (rotationRight.position(DEGREES) > 340 and direction == FORWARD)):
            if difference > 5:
                liftLeft.stop(HOLD)      # left motor is ahead
                liftRight.set_velocity(20, PERCENT)
            elif difference < -5:
                liftRight.stop(HOLD)     # right motor is ahead
                liftLeft.set_velocity(20, PERCENT)
            else:
                lift.stop(HOLD)
            return

    liftLeft.set_velocity(leftSpeed, PERCENT)
    liftRight.set_velocity(rightSpeed, PERCENT)

    lift.spin(direction)

class LiftStage():
    notStarted = 0
    firstStage = 1
    secondStage = 2
    # thirdStage = 3
liftStage = LiftStage.notStarted

def ReadyLift():
    global liftStage, claw_toggle, liftTargetPosition, liftPosition, liftFinished
    if not readyLiftOn:
        return
    
    if liftStage == LiftStage.notStarted:
        liftStage = LiftStage.firstStage
        liftTargetPosition = LiftCorrespondingPosition(LiftStage.firstStage)
    ClawPneumatic2(False)
    liftAverage = (rotationLeft.position(DEGREES) + rotationRight.position(DEGREES)) / 2
    if liftStage == LiftStage.firstStage:
        if liftAverage > 0:
            RollerClaw2(True)
            Lift(REVERSE)
        else:
            liftStage = LiftStage.secondStage
    elif liftStage == LiftStage.secondStage:
        if liftAverage < 100:
            Lift(FORWARD)
        else:
            lift.stop(HOLD)
            RollerClaw2(False)
            Stopper2(True)
            ClawPneumatic2(True)
            liftStage = LiftStage.notStarted
            liftTargetPosition = LiftStage.notStarted
            liftPosition = LiftStage.notStarted
            liftFinished = True
            

def StartReadyLift():
    global readyLiftOn, liftFinished, scoreFinished
    if not readyLiftOn and liftFinished and scoreFinished:
        readyLiftOn = True


class LiftPosition():
    stage0 = 0
    stage1 = 1
    stage2 = 2
    stage3 = 3

def LiftCorrespondingPosition(position):
    if position == 0:
        return 0
    elif position == 1:
        return 50
    elif position == 2:
        return 160
    elif position == 3:
        return 270
    elif position == 4:
        return 350
    else:
        return 999

def LiftCorrespondingScorePosition(position):
    if position == 0:
        return -50
    elif position == 1:
        return 0
    elif position == 2:
        return 110
    elif position == 3:
        return 220
    elif position == 4:
        return 300
    else:
        return 999

liftTargetPosition = LiftPosition.stage0
liftPosition = LiftPosition.stage0
liftFinished = True
scoreFinished = True

def IncreaseLiftPosition():
    global liftTargetPosition, liftFinished
    if liftTargetPosition < 4:
        liftFinished = False
        liftTargetPosition += 1

def LiftToStage():
    global LiftPosition, liftPosition, liftFinished, liftTargetPosition
    if liftFinished:
        return

    direction = FORWARD
    liftAverage = (rotationLeft.position(DEGREES) + rotationRight.position(DEGREES)) / 2
    # if liftAverage > liftTargetPosition:
    #     direction = REVERSE
        
    if liftPosition == LiftPosition.stage0:
        liftPosition = LiftPosition.stage1
    if liftAverage < LiftCorrespondingPosition(liftTargetPosition) and direction == FORWARD:
        Lift(direction)
    elif liftAverage > LiftCorrespondingPosition(liftTargetPosition) and direction == REVERSE:
        Lift(direction)
    else:
        liftFinished = True
        liftPosition = liftTargetPosition
        ClawPneumatic2(True)
        lift.stop(HOLD)

scoreTargetAngle = 0
def GetStageBelow(current_angle):
    stage_angles = [50, 160, 270, 350]

    for i in range(len(stage_angles) - 1, -1, -1):
        if stage_angles[i] < current_angle:
            return i + 1 

    return 0 

PinReleaseStart = 0
def StartScore():
    global liftTargetPosition, scoreFinished, scoreTargetAngle, PinReleaseStart
    scoreFinished = False
    PinReleaseStart = 0

    if liftTargetPosition > 0:
        detected_stage = liftTargetPosition
    else:
        current_avg = (rotationLeft.position(DEGREES) + rotationRight.position(DEGREES)) / 2
        detected_stage = GetStageBelow(current_avg)

    scoreTargetAngle = LiftCorrespondingScorePosition(detected_stage)

def Score():
    global scoreFinished, liftTargetPosition, claw_spinning, liftPosition, LiftPosition, PinReleaseStart
    if scoreFinished:
        return
    
    liftAverage = (rotationLeft.position(DEGREES) + rotationRight.position(DEGREES)) / 2
    # if liftAverage < LiftCorrespondingScorePosition(liftTargetPosition):
    #     return
    
    if liftAverage > scoreTargetAngle and PinReleaseStart == 0:
        Lift(REVERSE)
    else:
        if PinReleaseStart == 0:
            lift.stop(HOLD)
            RollerClaw2(False)
            PinReleaseStart = brain.timer.time(MSEC)
        if brain.timer.time(MSEC) - PinReleaseStart < 300:
            claw_spinning = True
            claw.spin(REVERSE)
        else:
            # Phase 3: Finish scoring and reset for next cycle
            claw_spinning = False
            claw.stop(COAST)
            scoreFinished = True
            liftTargetPosition = LiftPosition.stage0
            liftPosition = LiftPosition.stage0

def RedLeftAuton():
    global claw_spinning
    inertial.set_heading(0, DEGREES)
    while optical.is_near_object() and not CorrectColour(optical.hue()):
        sideRoller.spin(FORWARD)
        wait(20, MSEC)
    sideRoller.stop(HOLD)
    # lift.spin_to_position(100, DEGREES, wait=False)
    # RollerClaw2(False)
    # Stopper2(True)
    # ClawPneumatic2(True)
    # drivetrain.drive_for(FORWARD, 1200, MM)
    # drivetrain.turn_to_heading(90, DEGREES)
    # drivetrain.drive_for(FORWARD, 1200, MM)
    # lift.spin_to_position(-140, DEGREES, wait=False)
    # wait(750, MSEC)
    # RollerClaw2(False)
    # claw_spinning = True
    # claw.spin(REVERSE)
    # drivetrain.drive_for(REVERSE, 900, MM)
    # drivetrain.turn_to_heading(35, DEGREES)
    # RollerClaw2(True)
    # drivetrain.drive_for(FORWARD, 1800, MM)
    # drivetrain.turn_to_heading(180, DEGREES)
    # lift.spin_to_position(270, DEGREES, wait=False)
    # drivetrain.drive_for(FORWARD, 1200, MM)
    # lift.spin_to_position(0, DEGREES, wait=False)
    # wait(750, MSEC)
    # RollerClaw2(False)
    # claw_spinning = True
    # claw.spin(REVERSE)

def RedRightAuton():
    global claw_spinning
    inertial.set_heading(0, DEGREES)
    while optical.is_near_object() and not CorrectColour(optical.hue()):
        sideRoller.spin(FORWARD)
        wait(20, MSEC)
    sideRoller.stop(HOLD)

def BlueLeftAuton():
    global claw_spinning
    inertial.set_heading(0, DEGREES)
    while optical.is_near_object() and not CorrectColour(optical.hue()):
        sideRoller.spin(FORWARD)
        wait(20, MSEC)
    sideRoller.stop(HOLD)
    lift.spin_to_position(100, DEGREES, wait=False)
    RollerClaw2(False)
    Stopper2(True)
    ClawPneumatic2(True)
    drivetrain.drive_for(FORWARD, 1200, MM)
    drivetrain.turn_to_heading(90, DEGREES)
    drivetrain.drive_for(FORWARD, 1200, MM)
    lift.spin_to_position(-140, DEGREES, wait=False)
    wait(750, MSEC)
    RollerClaw2(False)
    claw_spinning = True
    claw.spin(REVERSE)
    # drivetrain.drive_for(REVERSE, 900, MM)
    # drivetrain.turn_to_heading(35, DEGREES)
    # RollerClaw2(True)
    # drivetrain.drive_for(FORWARD, 1800, MM)
    # drivetrain.turn_to_heading(180, DEGREES)
    # lift.spin_to_position(270, DEGREES, wait=False)
    # drivetrain.drive_for(FORWARD, 1200, MM)
    # lift.spin_to_position(0, DEGREES, wait=False)
    # wait(750, MSEC)
    # RollerClaw2(False)
    # claw_spinning = True
    # claw.spin(REVERSE)

def BlueRightAuton():
    global claw_spinning
    inertial.set_heading(0, DEGREES)
    while optical.is_near_object() and not CorrectColour(optical.hue()):
        sideRoller.spin(FORWARD)
        wait(20, MSEC)
    sideRoller.stop(HOLD)
    # lift.spin_to_position(100, DEGREES, wait=False)
    # RollerClaw2(False)
    # Stopper2(True)
    # ClawPneumatic2(True)
    # drivetrain.drive_for(FORWARD, 1200, MM)
    # drivetrain.turn_to_heading(-90, DEGREES)
    # drivetrain.drive_for(FORWARD, 1200, MM)
    # lift.spin_to_position(-140, DEGREES, wait=False)
    # wait(750, MSEC)
    # RollerClaw2(False)
    # claw_spinning = True
    # claw.spin(REVERSE)
    # drivetrain.drive_for(REVERSE, 900, MM)
    # drivetrain.turn_to_heading(-35, DEGREES)
    # RollerClaw2(True)
    # drivetrain.drive_for(FORWARD, 1800, MM)
    # drivetrain.turn_to_heading(180, DEGREES)
    # lift.spin_to_position(270, DEGREES, wait=False)
    # drivetrain.drive_for(FORWARD, 1200, MM)
    # lift.spin_to_position(0, DEGREES, wait=False)
    # wait(750, MSEC)
    # RollerClaw2(False)
    # claw_spinning = True
    # claw.spin(REVERSE)

#region ===COMPETITION PHASES===
def pre_auton():
    global redAlliance, startingLeft

    print("1")
    # settings
    LiftInitialise()
    intake.set_max_torque(100, PERCENT)
    intake.set_velocity(100, PERCENT)
    lift.set_position(0, DEGREES)
    lift.set_velocity(100, PERCENT)
    lift.set_max_torque(100, PERCENT)
    lift.set_stopping(HOLD)
    claw.set_velocity(100, PERCENT)
    sideRoller.set_max_torque(100, PERCENT)
    sideRoller.set_velocity(100, PERCENT)
    optical.set_light(LedStateType.ON)
    optical.set_light_power(100, PERCENT)
    inertial.set_heading(0, DEGREES)
    drivetrain.set_drive_velocity(50, PERCENT)
    drivetrain.set_turn_velocity(50, PERCENT)

    # controller callbacks (only A and X)
    controller.buttonA.pressed(ClawPneumatic)
    controller.buttonX.pressed(RollerClaw)

    brain.screen.set_fill_color(Color.RED)
    brain.screen.draw_rectangle(0, 0, 240, 240)
    brain.screen.set_fill_color(Color.BLUE)
    brain.screen.draw_rectangle(240, 0, 480, 240)

    while not brain.screen.pressing():
        wait(20, MSEC)

    redAlliance = brain.screen.x_position() < 240

    brain.screen.set_fill_color(Color.WHITE)
    brain.screen.draw_rectangle(0, 0, 240, 240)
    brain.screen.set_cursor(6, 10)
    brain.screen.set_pen_color(Color.BLACK)
    brain.screen.print("Left")

    brain.screen.set_fill_color(Color.BLACK)
    brain.screen.draw_rectangle(240, 0, 480, 240)
    brain.screen.set_cursor(6, 36)
    brain.screen.set_pen_color(Color.WHITE)
    brain.screen.print("Right")

    wait(500, MSEC)

    while not brain.screen.pressing():
        wait(20, MSEC)

    brain.screen.clear_screen()
    brain.screen.set_pen_color(Color.WHITE)
    brain.screen.set_cursor(1, 1)

    if brain.screen.x_position() < 240:
        startingLeft = True
        brain.screen.print("Red Left" if redAlliance else "Blue Left")
    else:
        startingLeft = False
        brain.screen.print("Red Right" if redAlliance else "Blue Right")

def autonomous():
    if redAlliance and startingLeft:
        RedLeftAuton()
    elif redAlliance and not startingLeft:
        RedRightAuton()
    elif not redAlliance and startingLeft:
        BlueLeftAuton()
    else:
        BlueRightAuton()


def user_control():
    global claw_toggle, intake_spinning, readyLiftOn, liftFinished, scoreFinished, claw_spinning
    drivetrain.set_stopping(BRAKE)

    up_prev = False
    down_prev = False
    right_prev = False
    last_print = 0

    while True:
        Curvature()

        # Edge-detected macro buttons
        up_now = controller.buttonUp.pressing()
        if up_now and not up_prev:
            IncreaseLiftPosition()
        up_prev = up_now

        down_now = controller.buttonDown.pressing()
        if down_now and not down_prev:
            StartScore()
        down_prev = down_now

        right_now = controller.buttonRight.pressing()
        if right_now and not right_prev:
            StartReadyLift()
        right_prev = right_now

        # Intake
        if controller.buttonL1.pressing():
            intake_spinning = True
            intake.spin(FORWARD)
            Stopper2(False)
        elif controller.buttonL2.pressing():
            intake_spinning = True
            intake.spin(REVERSE)
        else:
            intake_spinning = False
            intake.stop(COAST)

        # Manual R1/R2 overrides any active macro
        if controller.buttonR1.pressing() or controller.buttonR2.pressing():
            readyLiftOn = False
            liftFinished = True
            scoreFinished = True

        # Single lift controller per tick
        if readyLiftOn:
            ReadyLift()
            if liftStage == LiftStage.notStarted:
                readyLiftOn = False
        elif not liftFinished:
            LiftToStage()
        elif not scoreFinished:
            Score()
        elif controller.buttonR1.pressing():
            Lift(FORWARD)
        elif controller.buttonR2.pressing():
            Lift(REVERSE)
        else:
            lift.stop(HOLD)

        # Claw
        if controller.buttonY.pressing():
            RollerClaw2(False)
            claw_spinning = True
            claw.spin(REVERSE)
        elif scoreFinished:
            claw_spinning = False

        if claw_toggle:
            claw.spin(FORWARD)
        elif not claw_spinning:
            claw.stop(COAST)

        # Side roller
        if controller.buttonLeft.pressing():
            sideRoller.spin(REVERSE)
        elif optical.is_near_object() and not CorrectColour(optical.hue()):
            sideRoller.spin(FORWARD)
        elif controller.buttonB.pressing():
            sideRoller.spin(FORWARD)
        else:
            sideRoller.stop(HOLD)

        # Throttled controller screen debug (every 250ms so radio isn't flooded)
        if brain.timer.time(MSEC) - last_print > 250:
            last_print = brain.timer.time(MSEC)
            controller.screen.set_cursor(1, 1)
            controller.screen.print("L:" + str(int(rotationLeft.position(DEGREES))) + " R:" + str(int(rotationRight.position(DEGREES))) + "    ")
            controller.screen.set_cursor(2, 1)
            controller.screen.print("T:" + str(liftTargetPosition) + " F:" + str(liftFinished) + " S:" + str(scoreFinished) + "  ")

        wait(20, MSEC)


# create competition instance
comp = Competition(user_control, autonomous)
pre_auton()
