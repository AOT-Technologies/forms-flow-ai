package org.bpm.utils.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import lombok.Data;

import java.util.Date;

@Data
@JsonIgnoreProperties(ignoreUnknown = true)
public class TaskDto {
    /** The ID. */
    private String id;
    /** The name. */
    private String name;
    /** The assignee. */
    private String assignee;
    /** The creation date. */
    private Date created;
    /** The due date. */
    private Date due;
    /** The follow-up date. */
    private Date followUp;
    /** The description. */
    private String description;
    /** The parent task ID. */
    private String parentTaskId;
    /** The priority. */
    private int priority;
    /** The process definition ID. */
    private String processDefinitionId;
    /** The process instance ID. */
    private String processInstanceId;
    /** The task definition key. */
    private String taskDefinitionKey;
    /** The tenant ID. */
    private String tenantId;
}
