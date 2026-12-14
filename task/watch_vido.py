# Copyright (c) 2025 Mortal004
# All rights reserved.
# This software is provided for non-commercial use only.
# For more information, see the LICENSE file in the root directory of this project.
import json
import random
from selenium.common import (ElementClickInterceptedException, ElementNotInteractableException,
                             NoAlertPresentException, NoSuchElementException, StaleElementReferenceException)
import time
import ast

from selenium.webdriver.common.action_chains import ActionChains

from task.tool.DeepSeekAsk import DeepSeekAsk
from task.tool import color
import pyautogui
from selenium.webdriver.common.by import By
import itertools

from task.tool.common import save_record
from task.tool.face import delete_face_popup

drag_progress_condition = True


def click_video_progress_end(driver,pass_vido):
    global drag_progress_condition
    if pass_vido and drag_progress_condition:
        print(color.green('尝试拖动视频进度条'), flush=True)
        driver.execute_script("""
                    var video = document.querySelector('video');
                    if (video) {
                        video.currentTime = video.duration;
                    }
                """)
        drag_progress_condition=False
def generate_combinations_list(input_list):
    """
    返回列表形式的组合，完整组合放在第一位
    """
    n = len(input_list)

    if n == 3:
        # 三者都出现的情况（放在第一位）
        triple = [input_list.copy()]
        # 两两组合的所有可能
        pairs = [list(combo) for combo in itertools.combinations(input_list, 2)]
        return triple + pairs

    elif n == 4:
        # 取四个元素的情况（放在第一位）
        quadruple = [input_list.copy()]
        # 取三个元素的所有可能
        pairs = [list(combo) for combo in itertools.combinations(input_list, 2)]
        triples = [list(combo) for combo in itertools.combinations(input_list, 3)]
        return quadruple + triples + pairs
    else:
        return [input_list]

def check_internet(driver):
    try:
        internet_choice=driver.find_element(By.CSS_SELECTOR,"[class='ans-vjserrdisplay-opts']")
        # print(color.red('网络异常'), flush=True)
        choice_list=internet_choice.find_elements(By.CSS_SELECTOR,"[name='ans-vjserrdisplay-opt']")
        for choice in choice_list:
            choice.click()
    except:
        pass

def get_answer(API,question,typ):
    answer = []
    try:
        answer = DeepSeekAsk(API, question, typ)
    except Exception as e:
        print(f'答题时出错了{e}',flush=True)
    return answer

def finish_video_question(options_txt,options,answer,question_type):
    answer_num = []
    option_num = 0
    if question_type == '单选题' or question_type == '判断题':
        for option in options_txt:
            if answer[0] in option:
                break
            option_num += 1
        answer_num.append(option_num)
    elif question_type == '多选题':
        if len(answer) == 1:
            lst = answer[0]
        else:
            lst = answer
        for option in options_txt:
            for ans in lst:
                if ans in option:
                    answer_num.append(option_num)
            option_num += 1
        answer_num = list(set(answer_num))
    # 点击正确答案
    for ans in answer_num:
        checked=options[ans].find_elements(By.CSS_SELECTOR,'[checked="checked"]')
        if not checked:
            options[ans].click()
            time.sleep(1)
        else:
            print(color.yellow(f'已选择选项{ans}'), flush=True)
            continue

def check_video_question(driver,API,video_title_choice):
    try:
        element=driver.find_element(By.CLASS_NAME,'tkTopic')
        if not element.is_displayed():
            return False
    except (NoSuchElementException, StaleElementReferenceException):
        return False
    try:
        print(color.yellow('已检测到视频中有题目'), flush=True)
        question_title = element.find_element(By.CLASS_NAME, 'tkItem_title').text
        try:
            question_type=element.find_element(By.CLASS_NAME,'tkTopic_type').text
        except:
            question_type=element.find_element(By.CLASS_NAME,'tkTopic_title').text
        options = element.find_element(By.CLASS_NAME, 'tkItem_ul')
        options = options.find_elements(By.TAG_NAME, 'li')
        options_txt=[option.text for option in options]
        submit = element.find_element(By.ID, 'videoquiz-submit')
        if video_title_choice=='DeepSeek AI':
            answer = get_answer(API,question_title+'\n'+str(options_txt),question_type)
            if type(answer) is str:
                try:
                    answer = ast.literal_eval(answer)  # 转换为列表
                except:
                    answer = [answer]
            if not answer:
                print(color.red(f'答题失败,无答案'), flush=True)
                return True
            else:
                finish_video_question(options_txt,options,answer,question_type)
                submit.click()
        #随机答题
        try:
            if question_type=='单选题' or question_type=='判断题':
                for option in options:
                    option.click()
                    #提交
                    submit.click()
            elif question_type=='多选题':
                answer_lost=generate_combinations_list(options)
                last_ans_set=set()
                for answer in answer_lost:
                    now_ans_set=set(answer)
                    # 使用 ^ 运算符计算对称差集
                    different_elements = now_ans_set ^ last_ans_set
                    for option in different_elements:
                        option.click()
                    last_ans_set=now_ans_set
                    #提交
                    submit.click()
        except:
            pass
        #继续学习
        try:
            continue_learn=element.find_element(By.ID,'videoquiz-continue')
            continue_learn.click()
        except :
            pass
        try:
            return_video=driver.find_element(By.CSS_SELECTOR, '[class="bntWhiteBorder ans-videoquiz-back fr"]')
            return_video.click()
        except:
            pass
    except:
        pass
    return True

def check_continue_learning(driver):
    buttons=driver.find_elements(By.XPATH,
                                 "//*[not(ancestor-or-self::*[@id='videoquiz-continue' or "
                                 "contains(concat(' ', normalize-space(@class), ' '), ' tkTopic ')])]"
                                 "[@aria-label='继续学习' or (self::input and @value='继续学习') or "
                                 "(normalize-space(.)='继续学习' and (self::button or self::a or "
                                 "@role='button' or (text()[normalize-space(.)='继续学习'] and "
                                 "not(ancestor::*[self::button or self::a or @role='button']))))]")
    found=False
    for button in buttons:
        try:
            if button.is_displayed():
                found=True
                if button.is_enabled():
                    button.click()
                    print(color.green('已点击继续学习'), flush=True)
                    return True
        except (ElementClickInterceptedException, ElementNotInteractableException, StaleElementReferenceException):
            continue
    return found

def check_vido_play(driver, last_time, current_time,speed,pass_face,vido_iframe):
    global b, pause_start_time
    with open(r'task/tool/account_info.json', 'r', encoding='utf-8') as f:
        account_info = json.load(f)
    if last_time == current_time and current_time != '':
        pause_duration = time.time() - pause_start_time
        b += 1
        if  pause_duration >= 2 and b!=3:
            try:
                print(color.red(f'当前视频播放被暂停,点击继续播放'), flush=True)
                driver.find_element(By.CSS_SELECTOR,
                                    '[class="vjs-play-control vjs-control vjs-button vjs-paused"]').click()
            except :
                print(color.red(f'点击失败'), flush=True)
                driver.switch_to.default_content()
                delete_face_popup(driver,pass_face)
                driver.switch_to.frame('iframe')
                driver.switch_to.frame(vido_iframe)
            pause_start_time = time.time()  # 记录第一次检测到暂停的时间
        elif b == 3 and int(speed) >= 2:
            # 当暂停时间间隔小于2秒时，执行原elif的代码
            try:
                if int(speed)>2:
                    print(color.red(f'当前视频已被设置不能调节高倍数，现在将倍数调至2倍'), flush=True)
                    new_speed=2
                    account_info['speed'] = '2'
                else:
                    new_speed=1
                    print(color.red(f'当前视频已被设置不能调节高倍数，现在将倍数调至1倍'), flush=True)
                    account_info['speed'] = '1'
                for j in range(int(int(speed) - new_speed) * 10):
                    pyautogui.press('a')
                    action = ActionChains(driver)
                    action.send_keys('a').perform()
                    time.sleep(0.1)
                print(color.green('调节成功'), flush=True)
                try:
                    driver.find_element(By.CSS_SELECTOR,
                                        '[class="vjs-play-control vjs-control vjs-button vjs-paused"]').click()
                except:
                    print(color.yellow(f'点击播放失败'), flush=True)
            except:
                pass
            with open(r'task/tool/account_info.json', 'w', encoding='utf-8') as fil:
                json.dump(account_info, fil)
        elif b==3 and int(speed)==1:
            raise Exception('视频播放异常')
    else:
        pause_start_time = 0  # 视频正常播放，重置暂停时间记录
        b=0

def handle_video_error_alert(driver):
    try:
        alert = driver.switch_to.alert
        alert_text = alert.text
        if "视频播放异常" in alert_text:
            print(color.red("检测到视频播放异常弹窗，尝试刷新页面..."))
            alert.accept()
            time.sleep(2)
            driver.refresh()
            # 刷新后需要重新进入 iframe，具体逻辑根据实际情况补充
            raise Exception('视频播放异常')
        else:
            alert.accept()
            raise Exception('视频播放异常')
    except NoAlertPresentException:
        return

def check_vido_finish(driver,i,time_start,vido_iframe,lock_screen,API,video_title_choice,speed,pass_face,review):
    global b, pause_start_time
    last_time = 0
    b = 0
    pause_start_time = 0
    h = 0
    # 判断是否完成任务
    while True:
        time.sleep(1)
        # 每次切换前先处理可能存在的弹窗
        # handle_video_error_alert(driver)
        driver.switch_to.default_content()
        driver.switch_to.frame('iframe')
        elements2 = driver.find_elements(By.CLASS_NAME, 'ans-job-icon-clear ')
        element2 = elements2[i]
        # 定位到该元素的上一级（父元素）
        parent_element2 = element2.find_element(By.XPATH, "..")
        # 获取 parent_element2 的class值
        parent_element2_class = parent_element2.get_attribute("class")
        txt = element2.get_attribute('aria-label')
        # print(parent_element2_class, flush=True)
        if (txt == '任务点已完成' or 'ans-attach-ct ans-job-finished' in parent_element2_class) and not review:
            # pyautogui.scroll(-250)
            print(color.green(f'已完成第{i + 1}个视频'), flush=True)
            time_end = time.time()
            print(color.green('总共耗费了%.2f秒.' % (time_end - time_start)), flush=True)
            sleep_time=random.randint(2,5)
            print(color.yellow(f'等待{sleep_time}秒后开始下一个任务点'), flush=True)
            time.sleep(sleep_time)
            break
        else:
            driver.switch_to.default_content()
            driver.switch_to.frame('iframe')
            driver.switch_to.frame(vido_iframe)
            check_internet(driver)
            if check_video_question(driver,API,video_title_choice) or check_continue_learning(driver):
                last_time = 0
                b = 0
                pause_start_time = 0
                continue
            element = driver.find_element(By.CLASS_NAME, 'vjs-current-time-display')
            current_time = element.text
            element = driver.find_element(By.CLASS_NAME, 'vjs-duration-display')
            total_time = element.text
            if total_time == '' or total_time == '0:00':
                total_time='1'
            check_vido_play(driver, last_time, current_time,speed,pass_face,vido_iframe)
            last_time = current_time
            if current_time == total_time and not review:
                if h == 0:
                    h += 1
                    try:
                        print(color.yellow('视频已播放完毕，但任务点仍未完成，开始重播'), flush=True)
                        driver.find_element(By.CSS_SELECTOR,
                                            '[class="vjs-play-control vjs-control vjs-button vjs-paused vjs-ended"]').click()
                    except:
                        print(color.red(f'点击失败'), flush=True)
                else:
                    print(color.green(f'已完成第{i + 1}个视频'), flush=True)
                    time_end = time.time()
                    print(color.green('总共耗费了%.2f秒.' % (time_end - time_start)), flush=True)
                    break
            elif current_time == total_time and review:
                print(color.yellow('视频已播放完毕'), flush=True)
                break
            if lock_screen:
                pyautogui.move(20, 0, )
                pyautogui.move(-20, 0)
    return True

def study_page(driver,course_name,lock_screen,API,video_title_choice,pass_vido,speed,pass_face,review):
    global drag_progress_condition
    driver.switch_to.default_content()
    driver.switch_to.frame('iframe')
    try:
        # 判断是否完成任务
        elements1 = driver.find_elements(By.CLASS_NAME, 'ans-job-icon-clear ')
        print(color.magenta(f'已检测到{len(elements1)}个视频包含有任务点'),flush=True)
    except:
        if review:
            print(color.red('复习模式，重新刷视频'),flush=True)
        else:
            pyautogui.scroll(-250)
            print(color.green('视频已完成,点击下一节'),flush=True)
            return

    for i in range(len(elements1)):
        drag_progress_condition = True
        element1=elements1[i]
        # 定位到该元素的上一级（父元素）
        parent_element = element1.find_element(By.XPATH, "..")
        try:
            # 获取 parent_element 的class值
            parent_element_class=parent_element.get_attribute("class")
            txt = element1.get_attribute('aria-label')
        except:
            txt = ''
            parent_element_class=''
        if (txt == '任务点未完成' and 'ans-attach-ct' in parent_element_class) or review:
            vido_iframe=element1.find_element(By.XPATH, "following-sibling::iframe[1]")
            driver.execute_script("arguments[0].scrollIntoView();", vido_iframe)
            driver.switch_to.frame(vido_iframe)
            print(color.green(f'开始播放第{i + 1}个视频'),flush=True)
            time_start=time.time()
            try:
                driver.find_element(By.CLASS_NAME,'vjs-big-play-button').click()
            except:
                pass
            #点击我知道了
            driver.switch_to.default_content()
            delete_face_popup(driver,pass_face)
            driver.switch_to.frame('iframe')
            driver.switch_to.frame(vido_iframe)

            try:
                element=driver.find_element(By.CLASS_NAME,'writeNote_vid_blue')
                element.click()
            except:
                pass
            try:
                print(color.blue('调节音量'), flush=True)
                element = driver.find_element(By.XPATH, '//*[@id="video"]/div[6]/div[6]')
                element.click()
                print(color.green('调节成功'), flush=True)
            except:
                print(color.yellow('未找到音量，或已经调节'), flush=True)

            time.sleep(1)
            element=driver.find_element(By.CLASS_NAME,'vjs-duration-display')
            total_time=element.text
            if  total_time=='' or total_time=='0:00':
                print(color.red('获取视频总时长失败'),flush=True)
            else:
                print(color.green(f'该视频总时长为：{total_time}'),flush=True)
            click_video_progress_end(driver,pass_vido)
            print(color.yellow('请不要将窗口最小化，这有可能导致脚本异常\n视频播放完毕会自动跳转\n正在观看视频中……'),flush=True)
            driver.switch_to.default_content()
            driver.switch_to.frame('iframe')
            check_vido_finish(driver,i,time_start,vido_iframe,lock_screen,API,video_title_choice,speed,pass_face,review)
            save_record(driver, course_name, time, vido_iframe, '视频')
        driver.switch_to.default_content()
        # check_face(driver,driver.current_url,'popDiv1 wid640  faceCollectQrPopVideo  popClass faceRecognition_0')
        driver.switch_to.frame('iframe')
    print(color.green('所有视频均已完成'),flush=True)
    return
