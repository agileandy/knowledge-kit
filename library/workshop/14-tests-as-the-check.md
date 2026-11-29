# Tests as the Check

## Tests decide when a task is done
The agent must not decide alone that a task is done. The tests decide. A task is done when the agreed tests pass and no other test fails.

## Red, then green
Use the red then green method:
1. Write a test for the new behavior.
2. Run the test. It must fail. This state is red.
3. Ask the agent to change the code.
4. Run the test again. It must pass. This state is green.

A test that was never red can be wrong. It can pass for the wrong reason.

## Fake services in tests
A test must not call a real service, such as a payment provider or a model provider. A real service is slow, costs money and can change. Use a fake service instead. A fake service returns fixed answers. With a fake service, the test gives the same result each time.

## Tip
Give the agent the test command in the context file. Tell the agent to run the tests after each change. Do not let the agent edit a test only to make it pass.
