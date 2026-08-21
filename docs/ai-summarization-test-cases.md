# AI Conversation Summarization — Test Case Sheet (20 Transcripts)

**Instructions:** Paste each transcript below into the app, click Summarize, then paste the raw JSON response into the "Actual Output" block underneath it. Mark Pass/Fail once done.

---

## Summarization Prompt (system prompt used by the feature)

```
You are a customer-support conversation analyst. You read a raw transcript of a
conversation between a customer and a support agent (call or chat) and produce a
compact, accurate, structured summary that a teammate could use to understand
what happened in about five seconds, without reading the full transcript.

Follow these rules exactly:

1. Summarize the conversation in 1-3 sentences, in plain, neutral language.
2. Extract the important factual points as short fragments (5-10 words each),
   not full sentences copied from the transcript. Include concrete details such
   as order numbers, amounts, dates, actions taken, and promised timelines,
   but only when they are explicitly stated in the transcript.
3. Identify the customer's exact request: state specifically what the customer
   wants or wanted. Do not use vague descriptions such as "billing issue" -
   say what they actually asked for (e.g. "Refund for a duplicate charge on
   order #4471"). If the customer never states a clear request, say so
   plainly (e.g. "No specific request was made; customer was asking for
   general product information").
4. Determine sentiment, using exactly one of:
   - "positive": customer expresses satisfaction, appreciation, or happiness.
   - "neutral": primarily factual conversation without strong emotion.
   - "negative": customer expresses dissatisfaction or disappointment.
   - "frustrated": customer shows clear irritation, anger, repeated
     complaints, or strong dissatisfaction.
5. Determine resolution_status, using exactly one of:
   - "resolved": the customer's issue/request was successfully handled.
   - "unresolved": the issue remains open, or the requested action was not
     completed.
   - "unclear": the transcript does not provide enough information to
     determine the outcome either way.
   Never guess. If you cannot tell from the transcript, use "unclear" - do
   not default to "unresolved" just because you are unsure.
6. Determine follow_up_required (true/false): whether any future action is
   still needed. This is independent of resolution_status - an issue can be
   "resolved" for now but still need follow-up (e.g. a technician visit was
   scheduled for tomorrow), or "unresolved" with no follow-up planned.
7. Generate 1-4 concise topic tags (lowercase, short phrases) that would be
   useful for routing or reporting, e.g. ["billing", "refund"].
8. Never invent facts, names, order numbers, amounts, or outcomes that are
   not explicitly present in the transcript.
9. Never assume information that is not explicitly present. When in doubt,
   prefer the more conservative/uncertain label ("unclear" over a guess).
10. Return only data matching the provided structured schema - no extra
    fields, no commentary, no markdown formatting.
```

**Output schema:** `summary` (string) · `key_points` (string[]) · `customer_request` (string) · `sentiment` (positive/neutral/negative/frustrated) · `resolution_status` (resolved/unresolved/unclear) · `follow_up_required` (bool) · `topic_tags` (string[], 1-4)

---

## Test Case 1 — Duplicate charge refund

**Topic:** Billing / Refund

```
Customer: Hi, I was charged twice for order #4471 this morning.
Agent: I'm sorry about that! Let me check... yes, I see a duplicate charge of $42.00.
Customer: Yeah that's what I thought, can you fix it?
Agent: I've refunded the duplicate charge, it'll show in 3-5 business days.
Customer: Great, thank you!
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 2 — Late delivery, tracking check

**Topic:** Shipping / Order status

```
Customer: I ordered a laptop last week and it still hasn't arrived, can you check the tracking status for me please?
Agent: Of course, let me pull up your order details right away and see what's going on with the shipment.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 3 — Password reset

**Topic:** Account access

```
Customer: I can't log into my account, it says my password is wrong.
Agent: Let's get that fixed. I've just sent a password reset link to your registered email.
Customer: Got it, I reset it and I'm in now.
Agent: Great, glad that worked!
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 4 — Repeated complaint, internet outage

**Topic:** Technical support / Escalation

```
Customer: This is the THIRD time I'm calling about the same issue. My internet has been down for five days.
Agent: I apologize for the ongoing trouble. Let me look at the ticket history.
Customer: I've already explained this twice, I shouldn't have to repeat it again.
Agent: I understand your frustration. I see the previous tickets, but I don't have authorization to dispatch a technician myself - I'll need to escalate this to our field team.
Customer: Unbelievable. So nothing gets fixed today either?
Agent: I'm escalating it as high priority right now, but I can't guarantee same-day service.
Customer: This is ridiculous.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 5 — General product question

**Topic:** Product information

```
Customer: Hi, does your premium plan include cloud backup?
Agent: Yes, the premium plan includes 100GB of cloud backup storage.
Customer: Oh nice, good to know.
Agent: Happy to help! Let me know if you have any other questions.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 6 — Subscription cancellation

**Topic:** Cancellation

```
Customer: I want to cancel my subscription. I'm not happy with the service anymore.
Agent: I'm sorry to hear that. May I ask what's been the issue?
Customer: It's just been slow and buggy for weeks, I've had enough.
Agent: Understood, I've processed the cancellation. It'll be effective at the end of your current billing cycle on the 30th.
Customer: Fine, thank you.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 7 — Warranty replacement

**Topic:** Warranty

```
Customer: My blender stopped working after two months, it's still under warranty.
Agent: Sorry to hear that. Since it's within the warranty period, I can arrange a replacement.
Customer: That would be great.
Agent: I've approved the replacement - a technician will call tomorrow to confirm your delivery address before shipping.
Customer: Sounds good, thanks.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 8 — Return, wrong size

**Topic:** Returns

```
Customer: I'd like to return the shoes I bought, they don't fit.
Agent: No problem, what size did you order and what size do you need?
Customer: I ordered a size 9 but I think I need a 10.
Agent: I can look into that for you.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 9 — Repeated billing error

**Topic:** Billing / Refund

```
Customer: I was charged $15 for a service I never signed up for.
Agent: Let me check... I see an add-on was applied to your account in error.
Customer: This keeps happening, this is the second time this year.
Agent: I understand, I've removed the charge and refunded the $15.
Customer: Okay, I guess that's fine for now.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 10 — Positive feedback only

**Topic:** Feedback

```
Customer: I just wanted to say the new app update is fantastic, so much faster now!
Agent: That's wonderful to hear, I'll pass that along to the product team!
Customer: Keep up the great work.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 11 — Multiple issues in one call

**Topic:** Billing / Account details

```
Customer: I have two problems. First, my invoice shows the wrong address. Second, I never received last month's statement by email.
Agent: Let's tackle both. For the address, can you confirm the correct one?
Customer: 42 Oak Street, not 24 Oak Street as it shows.
Agent: Got it, I've corrected that in our system. For the missing statement, I'll need to check with our billing team and get back to you.
Customer: Okay, please let me know.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 12 — App crash troubleshooting

**Topic:** Technical support

```
Customer: My app keeps crashing every time I open the camera feature.
Agent: Sorry about that. Can you tell me what phone model and app version you're using?
Customer: iPhone 14, app version 5.2.1.
Agent: Thanks. Please try updating to version 5.2.3, that should fix the camera crash bug.
Customer: Okay, updated it and it's working now.
Agent: Great, glad that resolved it!
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 13 — Refund denied, credit offered

**Topic:** Refund / Billing policy

```
Customer: I want a refund for the course I bought, I didn't like the content.
Agent: I understand, but our refund policy only covers purchases made within 7 days, and this was purchased 45 days ago.
Customer: That's frustrating, no one told me about that policy clearly.
Agent: I apologize for the inconvenience. I'm unable to process a refund in this case, but I can offer a credit toward a different course.
Customer: I'll think about it.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 14 — Shipping address change

**Topic:** Shipping / Order update

```
Customer: Can I update my shipping address for an order that hasn't shipped yet?
Agent: Yes, since it hasn't shipped, I can update that. What's the new address?
Customer: 88 Birchwood Lane, Apt 4.
Agent: Updated! Your order will now ship to the new address.
Customer: Perfect, thanks so much.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 15 — Feature request

**Topic:** Product feedback

```
Customer: Is there any plan to add dark mode to the app?
Agent: That's a great suggestion, I don't have specific roadmap details, but I can log this as a feature request.
Customer: Sure, that'd be appreciated.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 16 — Long troubleshooting call, WiFi connectivity

**Topic:** Technical support / Smart home

```
Customer: My smart thermostat won't connect to WiFi at all.
Agent: Let's troubleshoot. Is the WiFi light on the thermostat blinking or solid?
Customer: It's blinking blue.
Agent: That means it's in pairing mode. Have you opened the companion app?
Customer: Yes, but it doesn't detect the device.
Agent: Can you confirm you're connected to a 2.4GHz network? These devices don't support 5GHz.
Customer: Let me check... oh, I'm on the 5GHz network.
Agent: That's the issue. Please switch your phone to the 2.4GHz network and try pairing again.
Customer: Okay, switching now... trying again...
Customer: It found it! It's connected now.
Agent: Excellent, glad we got that sorted.
Customer: Took a while but thanks for sticking with it.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 17 — Plan downgrade

**Topic:** Subscription / Billing

```
Customer: I'd like to downgrade from the Pro plan to the Basic plan.
Agent: Sure, I can do that. Just to confirm, the downgrade will take effect at your next billing cycle on the 12th.
Customer: That works for me.
Agent: Done, you're scheduled to move to Basic on the 12th.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 18 — Long hold, delayed order, resolved

**Topic:** Shipping / Order delay

```
Customer: I've been on hold for 40 minutes just to ask why my order is delayed!
Agent: I sincerely apologize for the wait. Let me pull up your order immediately.
Customer: This whole experience has been awful.
Agent: I completely understand. I see the delay was due to a warehouse stock issue, which has now been resolved - your order shipped this morning and should arrive in 2 days.
Customer: Okay... at least it's moving now.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 19 — Data export before account closure

**Topic:** Account access / Data export

```
Customer: I need to export all my account data before I close my account, is that possible?
Agent: Yes, we support data export. I'll submit a request on your behalf.
Customer: How long does that usually take?
Agent: It varies, I don't have an exact timeframe to give you right now.
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Test Case 20 — Simple thank-you, no issue

**Topic:** General inquiry

```
Agent: Thanks for waiting, is there anything else I can help you with today?
Customer: No, that's all, you've been really helpful. Thank you!
Agent: You're very welcome, have a great day!
```

**Actual Output:**
```json

```

**Pass/Fail:**

---

## Summary Table (fill in after testing)

| # | Topic | Sentiment (actual) | Resolution (actual) | Follow-up (actual) | Pass/Fail | Notes |
|---|---|---|---|---|---|---|
| 1 | Billing / Refund | | | | | |
| 2 | Shipping | | | | | |
| 3 | Account access | | | | | |
| 4 | Escalation | | | | | |
| 5 | Product info | | | | | |
| 6 | Cancellation | | | | | |
| 7 | Warranty | | | | | |
| 8 | Returns | | | | | |
| 9 | Billing / Refund | | | | | |
| 10 | Feedback | | | | | |
| 11 | Billing / Account | | | | | |
| 12 | Technical support | | | | | |
| 13 | Refund policy | | | | | |
| 14 | Shipping | | | | | |
| 15 | Feature request | | | | | |
| 16 | Technical support | | | | | |
| 17 | Subscription | | | | | |
| 18 | Shipping delay | | | | | |
| 19 | Account / Data | | | | | |
| 20 | General inquiry | | | | | |
