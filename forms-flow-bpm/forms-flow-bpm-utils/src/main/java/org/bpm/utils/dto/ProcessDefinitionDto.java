package org.bpm.utils.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import lombok.Data;

@Data
@JsonIgnoreProperties(ignoreUnknown = true)
public class ProcessDefinitionDto {
    /** The ID. */
    private String id;
    /** The key. */
    private String key;
    /** The tenant ID. */
    private String tenantId;
    /** The name. */
    private String name;
    /** The description. */
    private String description;
    /** The version. */
    private int version;
    /** The resource. */
    private String resource;
    /** The deployment ID. */
    private String deploymentId;
    /** The suspended. */
    private boolean suspended;
}
