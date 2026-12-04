import { applyMiddleware, combineReducers, createStore } from "redux";
import thunk from "redux-thunk";
import { RequestService } from "@formsflow/service";
import draftSubmission from "../../modules/draftReducer";
import {
  publicDraftCreate,
  publicDraftSubmit,
  publicDraftUpdate,
} from "../../apiManager/services/draftService";

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

describe("anonymous draft: create -> update -> submit", () => {
  const created = {
    id: 7, // the draft's own id
    applicationId: 42,
    _id: "3f1c2b7e-9a4d-4c1e-8f2a-5b6c7d8e9f01", // sent back as draftToken
    data: {},
  };

  beforeEach(() => {
    RequestService.httpPOSTRequestWithoutToken = jest.fn(() =>
      Promise.resolve({ data: created })
    );
    RequestService.httpPUTRequestWithoutToken = jest.fn((url) =>
      Promise.resolve({
        data: url.endsWith("/submit") ? { id: 42 } : "Updated 42 successfully",
      })
    );
  });

  it("keeps the draft token after autosave and submits to the application id", async () => {
    const store = createStore(
      combineReducers({ draft: draftSubmission }),
      applyMiddleware(thunk)
    );

    store.dispatch(publicDraftCreate({ formId: "form-1", data: {} }));
    await flush();
    expect(store.getState().draft.draftSubmission).toEqual(created);

    // Autosave: the update response is only a message and must not replace the draft.
    store.dispatch(publicDraftUpdate({ data: { name: "a" } }, 42, () => {}));
    await flush();
    expect(store.getState().draft.draftSubmission).toEqual(created);
    const [updateUrl, updateBody] =
      RequestService.httpPUTRequestWithoutToken.mock.calls[0];
    expect(updateUrl).toMatch(/\/public\/application\/42$/);
    expect(updateBody.draftToken).toBe(created._id);

    // Submit uses the application id from the stored draft and the same token.
    const done = jest.fn();
    const { applicationId } = store.getState().draft.draftSubmission;
    store.dispatch(publicDraftSubmit({ data: { name: "a" } }, applicationId, done));
    await flush();
    const [submitUrl, submitBody] =
      RequestService.httpPUTRequestWithoutToken.mock.calls[1];
    expect(submitUrl).toMatch(/\/public\/application\/42\/submit$/);
    expect(submitBody.draftToken).toBe(created._id);
    expect(done).toHaveBeenCalledWith(null, { id: 42 });
  });
});
